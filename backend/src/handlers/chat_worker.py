"""Chat worker: turns one queued message into an answer (invoked asynchronously by handlers/chat.py).

A message can hold up to oracle.MAX_QUESTIONS questions. Each gets its own engine reading and its own checked
answer (written in parallel), and the whole message counts as one question.
"""
from __future__ import annotations

import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from boto3.dynamodb.conditions import Key

from engine import oracle, prashna
from engine.questions import TOPICS, classify, find_date

from . import common
from .charts import natal_from_birth
from .chat import HISTORY_TTL_DAYS, give_back

RETRY_BUDGET_S = 420  # skip the corrective retry if the first pass already took this long (Lambda stops at 900 s)

# USD per million tokens: (input, output, cache read, cache write). Bedrock's global endpoints charge the same.
PRICES = {"claude-fable-5-2": (8.0, 40.0, 0.20, 10.0), "claude-opus-5-5": (4.0, 20.0, 0.20, 5.0)}


def cost_usd(model: str, u: dict) -> float:
    pin, pout, pcr, pcw = PRICES.get(model, PRICES["claude-opus-5-5"])
    return round((u.get("input_tokens", 0) * pin + u.get("output_tokens", 0) * pout
                  + u.get("cache_read_input_tokens", 0) * pcr + u.get("cache_creation_input_tokens", 0) * pcw) / 1e6, 4)


class Meter:
    """Tokens and dollars across every call of one message (calls can use different models)."""

    def __init__(self):
        self.usage: dict = {}
        self.cost = 0.0
        self.models: list[str] = []
        self._lock = threading.Lock()

    def add(self, model: str, u: dict) -> None:
        if not u:
            return
        with self._lock:
            self.usage = {k: self.usage.get(k, 0) + u.get(k, 0) for k in set(self.usage) | set(u)}
            self.cost = round(self.cost + cost_usd(model, u), 4)
            if model not in self.models:
                self.models.append(model)


def _set(job_id: str, **fields) -> None:
    names = {f"#{k}": k for k in fields}
    values = {f":{k}": v for k, v in fields.items()}
    common.alerts_table().update_item(Key={"pk": f"chatjob#{job_id}", "sk": "job"},
                                      UpdateExpression="SET " + ", ".join(f"#{k} = :{k}" for k in fields),
                                      ExpressionAttributeNames=names, ExpressionAttributeValues=values)


def headline_of(a: dict) -> str:
    if a.get("type") == "multi":
        return " / ".join(p.get("headline", "") for p in a.get("parts", []))
    return a.get("headline", "")


def _history(email: str, chart_id: str | None) -> list[dict]:
    items = common.alerts_table().query(KeyConditionExpression=Key("pk").eq(f"chat#{email}"),
                                        ScanIndexForward=False, Limit=6)["Items"]
    out = []
    for i in items:
        if chart_id and i.get("chart_id") != chart_id:
            continue
        try:
            a = json.loads(i.get("answer") or "{}")
        except ValueError:
            a = {}
        out.append({"question": i.get("question"), "headline": headline_of(a)})
    return list(reversed(out[:3]))


def _target(sub, tz) -> datetime | None:
    if not sub or not sub.target_date:
        return None
    try:
        y, m, d = (int(x) for x in sub.target_date.split("-"))
        hh, mm = 10, 0  # a dated event without a time: judge the working morning
        if sub.target_time:
            hh, mm = (int(x) for x in sub.target_time.split(":")[:2])
        return datetime(y, m, d, hh, mm, tzinfo=tz)
    except (ValueError, TypeError):
        return None


def summary_of(analysis: dict) -> dict:
    return {
        "topic": analysis["topic_label"],
        "consensus": analysis["consensus"],
        "pillars": [{"key": k, "name": v["name"], "score": v["score"], "label": v["label"], "weight": v["weight"]}
                    for k, v in analysis["pillars"].items()],
        "sensitivities": analysis["sensitivities"],
        "evidence": {e["id"]: e["text"] for e in analysis["evidence"]},
        "windows": analysis["timing_windows"],
        "target": analysis["target"],
    }


def _questions(plan, question: str, today) -> list:
    """The questions to answer: from the plan, or the whole message by keywords if the plan call failed."""
    if plan is not None and plan.questions:
        return plan.questions[:oracle.MAX_QUESTIONS]
    d = find_date(question, today)
    return [oracle.Ask(question=question, topic=classify(question), target_date=d or "", target_time="",
                       time_frame_end="")]


def _answer_one(sub, *, natal, tz, asked_at, place, number, context, history, deep, started, meter, errors,
                on_stage=None):
    """Engine reading + checked answer for one question. Returns (answer dict, analysis)."""
    analysis = prashna.analyse(
        natal, sub.question, sub.topic, target=_target(sub, tz), asked_at=asked_at,
        place=(place["latitude"], place["longitude"], place["timezone"]) if place else None,
        horary_number=number)
    dossier = oracle.dossier_with_windows(prashna.dossier(analysis, natal), analysis)
    if sub.time_frame_end:
        dossier += oracle.time_frame_note(analysis, sub.time_frame_end, asked_at.astimezone(tz).date().isoformat())
    if on_stage:
        on_stage()
    ans = None
    if oracle.provider() != "none":
        try:
            parsed, used, stop = oracle.answer(dossier, sub.question, context, history, deep=deep)
            for m, u in used:
                meter.add(m, u)
            if parsed is not None:
                problems = oracle.check(parsed, analysis)
                if problems and time.time() - started < RETRY_BUDGET_S:
                    retry, used, stop = oracle.answer(dossier, sub.question, context, history,
                                                      correction="; ".join(problems) + ". Previous answer: "
                                                      + parsed.model_dump_json()[:4000], deep=deep)
                    for m, u in used:
                        meter.add(m, u)
                    parsed = retry if retry is not None and not oracle.check(retry, analysis) else None
                    if parsed is None:
                        errors.append("check failed twice: " + "; ".join(problems)[:200])
                elif problems:
                    parsed = None
                if parsed is not None:
                    ans = {"type": "answer", **oracle.to_json(parsed)}
            elif stop == "refusal":
                ans = {"type": "declined", "headline": "This question can't be answered here.",
                       "summary": "Please rephrase it as a question about your own chart and life."}
            else:
                errors.append(f"no answer (stop: {stop})")
        except Exception as exc:  # noqa: BLE001 - the engine reading still goes out
            common.log.exception("answer call failed")
            errors.append(f"{type(exc).__name__}: {str(exc)[:300]}")
    if ans is None:
        # the engine's own reading still goes out, but the message isn't counted (or the ₹99 credit comes back)
        ans = {"type": "answer", **oracle.fallback_answer(analysis), "not_counted": True}
    ans["question"] = sub.question
    ans["topic"] = analysis["topic_label"]
    return ans, analysis


def handler(event, _context):
    job_id = event["job_id"]
    t = common.alerts_table()
    job = t.get_item(Key={"pk": f"chatjob#{job_id}", "sk": "job"}).get("Item")
    if not job or job.get("status") != "queued":
        return {"skipped": True}
    email = job["email"]
    mode = job.get("mode") or "standard"
    deep = mode == "deep"
    started = time.time()
    _set(job_id, status="running", stage="Reading your question")
    meter = Meter()
    errors: list[str] = []
    try:
        if job.get("chart_id"):
            item = common.users_table().get_item(Key={"user_id": job["chart_id"]}).get("Item")
            if not item or item.get("email") != email:
                raise ValueError("Chart not found")
            natal = json.loads(item["natal_json"])
        else:
            natal = natal_from_birth(json.loads(job["birth"]))
        place = json.loads(job["place"]) if job.get("place") else None
        tzname = place["timezone"] if place else natal["birth"]["timezone"]
        tz = ZoneInfo(tzname)
        asked_at = datetime.fromisoformat(job["asked_at"])
        today = asked_at.astimezone(tz).date()
        history = _history(email, job.get("chart_id"))

        plan = None
        if oracle.provider() != "none":
            try:
                plan, u, m = oracle.plan(job["question"], history, today.isoformat())
                meter.add(m, u)
            except Exception as exc:  # noqa: BLE001 - fall back to keywords
                common.log.exception("plan call failed")
                errors.append(f"plan {type(exc).__name__}: {str(exc)[:300]}")
        if plan is not None and plan.needs_clarification and plan.clarification:
            give_back(email, job["month"], mode)
            _finish(job, job_id, {"type": "clarify", "headline": plan.clarification, "summary": ""}, [], meter,
                    started, errors)
            return {"clarify": True}
        subs = _questions(plan, job["question"], today)
        number = job.get("horary_number") or (plan.horary_number if plan and 1 <= plan.horary_number <= 249 else None)
        context = (plan.context if plan else "") or ""
        if plan and plan.about_someone_else:
            context += " (The question mentions another person; this chart is the user's own.)"

        _set(job_id, stage="Casting your KP and Prashna charts" + (f" ({len(subs)} questions)" if len(subs) > 1 else ""))

        def writing():
            _set(job_id, stage="Thinking it through with the deepest reasoning model" if deep
                 else "Writing your answer" + ("s" if len(subs) > 1 else ""))

        common_args = dict(natal=natal, tz=tz, asked_at=asked_at, place=place, context=context, history=history,
                           deep=deep, started=started, meter=meter, errors=errors)
        # a KP number belongs to one question, the first; the others use the moment of asking
        with ThreadPoolExecutor(max_workers=len(subs)) as pool:
            futures = [pool.submit(_answer_one, s, number=int(number) if number and i == 0 else None,
                                   on_stage=writing if i == 0 else None, **common_args)
                       for i, s in enumerate(subs)]
            results = [f.result() for f in futures]
        parts = [r[0] for r in results]
        analyses = [r[1] for r in results]
        ans = parts[0] if len(parts) == 1 else {"type": "multi", "parts": parts,
                                                "not_counted": all(p.get("not_counted") or p["type"] == "declined"
                                                                   for p in parts)}
        if ans["type"] == "declined" or ans.get("not_counted"):
            give_back(email, job["month"], mode)
        _finish(job, job_id, ans, analyses, meter, started, errors, topic=subs[0].topic)
        return {"ok": True}
    except Exception as exc:  # noqa: BLE001
        common.log.exception("chat job failed")
        give_back(email, job["month"], mode)
        _set(job_id, status="error", stage="Failed", error="Something went wrong while reading your chart. "
                                                           "Your question was not counted; please try again.")
        return {"error": str(exc)[:200]}


def _finish(job: dict, job_id: str, ans: dict, analyses: list[dict], meter: Meter, started: float, errors: list[str],
            topic: str | None = None) -> None:
    now = common.now_utc()
    if len(analyses) == 1:
        summary = summary_of(analyses[0])
    elif analyses:
        summary = {"parts": [summary_of(a) for a in analyses]}
    else:
        summary = None
    model = "+".join(meter.models) or oracle.model_id(job.get("mode") == "deep")
    fields = dict(status="done", stage="Done", answer=json.dumps(ans), summary=json.dumps(summary) if summary else None,
                  model=model, cost_usd=str(meter.cost), seconds=str(round(time.time() - started, 1)))
    if errors:
        fields["llm_error"] = " | ".join(errors)[:900]
    _set(job_id, **fields)
    if ans.get("type") in ("answer", "multi"):
        common.alerts_table().put_item(Item={
            "pk": f"chat#{job['email']}", "sk": f"{now.isoformat()}#{job_id}", "job_id": job_id,
            "question": job["question"], "chart_id": job.get("chart_id"), "chart_name": job.get("chart_name"),
            "topic": topic, "mode": job.get("mode") or "standard", "answer": json.dumps(ans),
            "ttl": int(time.time()) + HISTORY_TTL_DAYS * 86400})
    first = ans["parts"][0] if ans.get("type") == "multi" else ans
    try:
        from . import activity
        activity.logs_table().put_item(Item=activity._clean({
            "pk": f"chatlog#{now.date().isoformat()}", "sk": f"{now.isoformat()}#{job_id}", "email": job["email"],
            "topic": topic, "type": ans.get("type"), "verdict": first.get("verdict"), "model": model,
            "mode": job.get("mode") or "standard", "parts": len(ans.get("parts", [])) or 1,
            "cost_usd": str(meter.cost), "seconds": str(round(time.time() - started, 1)),
            "tokens_in": meter.usage.get("input_tokens"), "tokens_out": meter.usage.get("output_tokens"),
            "engine_only": bool(first.get("engine_only")), "llm_error": (" | ".join(errors)[:300] or None),
            "ttl": activity._ttl()}))
    except Exception:  # noqa: BLE001
        common.log.exception("chat log failed")


__all__ = ["handler", "TOPICS", "timedelta", "timezone"]
