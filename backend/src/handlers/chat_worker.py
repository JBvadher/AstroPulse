"""Chat worker: turns one queued question into an answer (invoked asynchronously by handlers/chat.py)."""
from __future__ import annotations

import json
import time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from boto3.dynamodb.conditions import Key

from engine import oracle, prashna
from engine.questions import TOPICS, classify, find_date

from . import common
from .charts import natal_from_birth
from .chat import HISTORY_TTL_DAYS, give_back

RETRY_BUDGET_S = 420  # skip the corrective retry if the first pass already took this long (Lambda stops at 900 s)

# USD per million tokens: (input, output, cache read, cache write)
PRICES = {"claude-fable-5-2": (8.0, 40.0, 0.20, 10.0), "claude-opus-5-5": (4.0, 20.0, 0.20, 5.0)}


def cost_usd(model: str, u: dict) -> float:
    pin, pout, pcr, pcw = PRICES.get(model, PRICES["claude-opus-5-5"])
    return round((u.get("input_tokens", 0) * pin + u.get("output_tokens", 0) * pout
                  + u.get("cache_read_input_tokens", 0) * pcr + u.get("cache_creation_input_tokens", 0) * pcw) / 1e6, 4)


def _add(a: dict, b: dict) -> dict:
    return {k: a.get(k, 0) + b.get(k, 0) for k in set(a) | set(b)}


def _set(job_id: str, **fields) -> None:
    names = {f"#{k}": k for k in fields}
    values = {f":{k}": v for k, v in fields.items()}
    common.alerts_table().update_item(Key={"pk": f"chatjob#{job_id}", "sk": "job"},
                                      UpdateExpression="SET " + ", ".join(f"#{k} = :{k}" for k in fields),
                                      ExpressionAttributeNames=names, ExpressionAttributeValues=values)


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
        out.append({"question": i.get("question"), "headline": a.get("headline", "")})
    return list(reversed(out[:3]))


def _target(plan, tz) -> datetime | None:
    if not plan or not plan.target_date:
        return None
    try:
        y, m, d = (int(x) for x in plan.target_date.split("-"))
        hh, mm = 10, 0  # a dated event without a time: judge the working morning
        if plan.target_time:
            hh, mm = (int(x) for x in plan.target_time.split(":")[:2])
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
    usage: dict = {}
    model = oracle.model_id(deep)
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
        history = _history(email, job.get("chart_id"))

        try:
            plan, u = oracle.plan(job["question"], history, asked_at.astimezone(tz).date().isoformat(), deep=deep)
            usage = _add(usage, u)
        except Exception:  # noqa: BLE001 - fall back to keywords
            common.log.exception("plan call failed")
            plan = None
        if plan is not None and plan.needs_clarification and plan.clarification:
            give_back(email, job["month"], mode)
            _finish(job, job_id, {"type": "clarify", "headline": plan.clarification, "summary": ""}, None, usage, model,
                    started)
            return {"clarify": True}
        topic = plan.topic if plan else classify(job["question"])
        target = _target(plan, tz)
        if target is None and not plan:
            d = find_date(job["question"], asked_at.astimezone(tz).date())
            if d:
                target = datetime.fromisoformat(d).replace(hour=10, tzinfo=tz)
        number = job.get("horary_number") or (plan.horary_number if plan and 1 <= plan.horary_number <= 249 else None)

        _set(job_id, stage="Casting your KP and Prashna charts")
        analysis = prashna.analyse(
            natal, job["question"], topic, target=target, asked_at=asked_at,
            place=(place["latitude"], place["longitude"], place["timezone"]) if place else None,
            horary_number=int(number) if number else None)
        dossier = oracle.dossier_with_windows(prashna.dossier(analysis, natal), analysis)
        _set(job_id, stage="Weighing natal promise, Dasha, transits and Prashna")

        context = (plan.context if plan else "") or ""
        if plan and plan.about_someone_else:
            context += " (The question mentions another person; this chart is the user's own.)"
        ans = None
        try:
            _set(job_id, stage="Thinking it through with the deepest reasoning model" if deep else "Writing your answer")
            parsed, u, stop = oracle.answer(dossier, job["question"], context, history, deep=deep)
            usage = _add(usage, u)
            if parsed is not None:
                problems = oracle.check(parsed, analysis)
                if problems and time.time() - started < RETRY_BUDGET_S:
                    _set(job_id, stage="Double-checking every reason against your chart")
                    retry, u, stop = oracle.answer(dossier, job["question"], context, history,
                                                   correction="; ".join(problems) + ". Previous answer: "
                                                   + parsed.model_dump_json()[:4000], deep=deep)
                    usage = _add(usage, u)
                    if retry is not None and not oracle.check(retry, analysis):
                        parsed = retry
                    else:
                        parsed = None
                elif problems:
                    parsed = None
                if parsed is not None:
                    ans = {"type": "answer", **oracle.to_json(parsed)}
            elif stop == "refusal":
                ans = {"type": "declined", "headline": "This question can't be answered here.",
                       "summary": "Please rephrase it as a question about your own chart and life."}
        except Exception:  # noqa: BLE001 - the engine reading still goes out
            common.log.exception("answer call failed")
        if ans is None:
            # the engine's own reading still goes out, but the question isn't counted (or the ₹99 credit comes back)
            ans = {"type": "answer", **oracle.fallback_answer(analysis), "not_counted": True}
        if ans["type"] == "declined" or ans.get("not_counted"):
            give_back(email, job["month"], mode)
        _finish(job, job_id, ans, analysis, usage, model, started, topic=topic)
        return {"ok": True}
    except Exception as exc:  # noqa: BLE001
        common.log.exception("chat job failed")
        give_back(email, job["month"], mode)
        _set(job_id, status="error", stage="Failed", error="Something went wrong while reading your chart. "
                                                           "Your question was not counted; please try again.")
        return {"error": str(exc)[:200]}


def _finish(job: dict, job_id: str, ans: dict, analysis: dict | None, usage: dict, model: str, started: float,
            topic: str | None = None) -> None:
    now = common.now_utc()
    cost = cost_usd(model, usage) if usage else 0.0
    summary = summary_of(analysis) if analysis else None
    _set(job_id, status="done", stage="Done", answer=json.dumps(ans), summary=json.dumps(summary) if summary else None,
         model=model, cost_usd=str(cost), seconds=str(round(time.time() - started, 1)))
    if ans.get("type") == "answer":
        common.alerts_table().put_item(Item={
            "pk": f"chat#{job['email']}", "sk": f"{now.isoformat()}#{job_id}", "job_id": job_id,
            "question": job["question"], "chart_id": job.get("chart_id"), "chart_name": job.get("chart_name"),
            "topic": topic, "mode": job.get("mode") or "standard", "answer": json.dumps(ans),
            "ttl": int(time.time()) + HISTORY_TTL_DAYS * 86400})
    try:
        from . import activity
        activity.logs_table().put_item(Item=activity._clean({
            "pk": f"chatlog#{now.date().isoformat()}", "sk": f"{now.isoformat()}#{job_id}", "email": job["email"],
            "topic": topic, "type": ans.get("type"), "verdict": ans.get("verdict"), "model": model,
            "mode": job.get("mode") or "standard",
            "cost_usd": str(cost), "seconds": str(round(time.time() - started, 1)),
            "tokens_in": usage.get("input_tokens"), "tokens_out": usage.get("output_tokens"),
            "engine_only": bool(ans.get("engine_only")), "ttl": activity._ttl()}))
    except Exception:  # noqa: BLE001
        common.log.exception("chat log failed")


__all__ = ["handler", "TOPICS", "timedelta", "timezone"]
