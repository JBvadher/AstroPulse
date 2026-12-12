"""Ask Astro Pulse (Pro): question answering from the user's own chart.

POST /api/chat/ask      {question, chart_id? | birth?, horary_number?, place?: {latitude, longitude, timezone?, name},
                         mode?: "standard" | "deep"} -> {job_id, used, limit, mode, deep_credits}. The answer is computed by the chat worker (it can take a minute
                        or two, longer than API Gateway allows), so the browser polls the job.
GET  /api/chat/job/{id} -> {status: queued|running|done|error, stage, answer?, error?}
GET  /api/chat/history  -> {items, used, limit}

Each Pro month includes CHAT_MONTHLY_LIMIT standard answers (admins unlimited). A "deep" answer uses the most capable
model and spends one paid deep credit (₹99 each, see plans.py) instead of the monthly allowance. Either is reserved
when asked and given back if it fails, if the model can't write the answer, or if we only ask the user to clarify.
"""
from __future__ import annotations

import json
import os
import secrets
import time

import boto3
from boto3.dynamodb.conditions import Key

from . import activity, auth, common, plans

MAX_QUESTION = 600
JOB_TTL_DAYS = 30
HISTORY_TTL_DAYS = 400


def monthly_limit() -> int:
    return int(os.environ.get("CHAT_MONTHLY_LIMIT", "5"))


def _month() -> str:
    return common.now_utc().strftime("%Y-%m")


def usage(email: str) -> int:
    item = common.alerts_table().get_item(Key={"pk": f"chatq#{email}", "sk": _month()}).get("Item") or {}
    return int(item.get("count", 0))


def reserve(email: str) -> bool:
    """Atomically take one question from this month's allowance."""
    if auth.is_admin(email):
        common.alerts_table().update_item(
            Key={"pk": f"chatq#{email}", "sk": _month()}, UpdateExpression="ADD #c :one SET #t = :ttl",
            ExpressionAttributeNames={"#c": "count", "#t": "ttl"},
            ExpressionAttributeValues={":one": 1, ":ttl": int(time.time()) + 70 * 86400})
        return True
    t = common.alerts_table()
    try:
        t.update_item(Key={"pk": f"chatq#{email}", "sk": _month()}, UpdateExpression="ADD #c :one SET #t = :ttl",
                      ConditionExpression="attribute_not_exists(#c) OR #c < :lim",
                      ExpressionAttributeNames={"#c": "count", "#t": "ttl"},
                      ExpressionAttributeValues={":one": 1, ":lim": monthly_limit(), ":ttl": int(time.time()) + 70 * 86400})
        return True
    except t.meta.client.exceptions.ConditionalCheckFailedException:
        return False


def refund(email: str, month: str) -> None:
    try:
        common.alerts_table().update_item(Key={"pk": f"chatq#{email}", "sk": month}, UpdateExpression="ADD #c :m",
                                          ConditionExpression="#c > :z", ExpressionAttributeNames={"#c": "count"},
                                          ExpressionAttributeValues={":m": -1, ":z": 0})
    except Exception:  # noqa: BLE001
        common.log.warning("chat refund skipped")


def give_back(email: str, month: str, mode: str | None) -> None:
    """Return whatever a question used: a deep credit or one of this month's standard answers."""
    if mode == "deep":
        try:
            plans.return_deep_credit(email)
        except Exception:  # noqa: BLE001
            common.log.exception("deep credit refund failed")
    else:
        refund(email, month)


def _own_chart(email: str, chart_id: str) -> dict | None:
    item = common.users_table().get_item(Key={"user_id": chart_id}).get("Item")
    return item if item and item.get("email") == email else None


def _validate_place(p) -> dict | None:
    if not isinstance(p, dict):
        return None
    try:
        lat, lon = float(p["latitude"]), float(p["longitude"])
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            return None
        tz = str(p.get("timezone") or "") or common.timezone_for(lat, lon)
        from zoneinfo import ZoneInfo
        ZoneInfo(tz)
        return {"latitude": lat, "longitude": lon, "timezone": tz, "name": str(p.get("name", ""))[:120]}
    except Exception:  # noqa: BLE001
        return None


def handler(event, _context):
    session, err = auth.require_session(event)
    if err:
        return err
    email = session["email"]
    method = event.get("requestContext", {}).get("http", {}).get("method", "GET").upper()
    path = event.get("rawPath", "").rstrip("/")

    if path == "/api/chat/history" and method == "GET":
        items = common.alerts_table().query(KeyConditionExpression=Key("pk").eq(f"chat#{email}"),
                                            ScanIndexForward=False, Limit=30)["Items"]
        out = []
        for i in items:
            out.append({"id": i.get("job_id"), "at": i.get("sk", "")[:25], "question": i.get("question"),
                        "chart_id": i.get("chart_id"), "chart_name": i.get("chart_name"), "topic": i.get("topic"),
                        "mode": i.get("mode") or "standard",
                        "answer": json.loads(i["answer"]) if i.get("answer") else None})
        return common.response(200, {"items": out, "used": usage(email), "limit": None if auth.is_admin(email) else monthly_limit(),
                                     "deep_credits": plans.get_plan(email).get("deep_credits", 0)})

    if path.startswith("/api/chat/job/") and method == "GET":
        job_id = path.rsplit("/", 1)[-1]
        item = common.alerts_table().get_item(Key={"pk": f"chatjob#{job_id}", "sk": "job"}).get("Item")
        if not item or item.get("email") != email:
            return common.response(404, {"error": "Not found."})
        body = {"id": job_id, "status": item.get("status"), "stage": item.get("stage"), "error": item.get("error"),
                "mode": item.get("mode") or "standard", "question": item.get("question")}
        if item.get("answer"):
            body["answer"] = json.loads(item["answer"])
        if item.get("summary"):
            body["summary"] = json.loads(item["summary"])
        if item.get("llm_error") and auth.is_admin(email):
            body["admin_note"] = item["llm_error"]  # why an answer fell back to the engine, for the site owner only
        return common.response(200, body)

    if path == "/api/chat/ask" and method == "POST":
        if not plans.at_least(email, "premium"):
            return common.response(402, {"error": "Ask Astro Pulse is part of Astro Pulse Pro.", "plan_required": "premium"})
        if common.rate_limited(f"chat#{email}", 12, 3600):
            return common.response(429, {"error": "Too many questions in a short time. Please wait a little."})
        try:
            data = common.parse_json_body(event)
        except ValueError:
            return common.response(400, {"error": "Invalid request."})
        question = " ".join(str(data.get("question", "")).split())[:MAX_QUESTION]
        if len(question) < 8:
            return common.response(400, {"error": "Please write your question in a full sentence."})
        chart_id = str(data.get("chart_id") or "")
        birth = None
        chart_name = None
        if chart_id:
            chart = _own_chart(email, chart_id)
            if not chart:
                return common.response(404, {"error": "Chart not found."})
            chart_name = chart.get("name") or None
        else:
            try:
                birth = common.validate_birth_input(data.get("birth") or {}, require_email=False)
                if birth["latitude"] is None or not birth.get("timezone"):
                    birth = common.resolve_location(birth)
            except ValueError as exc:
                return common.response(400, {"error": f"Birth details: {exc}"})
            chart_name = birth.get("name")
        number = data.get("horary_number")
        try:
            number = int(number) if number not in (None, "", 0, "0") else None
        except (TypeError, ValueError):
            number = None
        if number is not None and not 1 <= number <= 249:
            return common.response(400, {"error": "The KP number must be between 1 and 249."})
        place = _validate_place(data.get("place"))
        mode = "deep" if data.get("mode") == "deep" else "standard"
        month = _month()
        if mode == "deep":
            if not plans.use_deep_credit(email):
                return common.response(402, {"error": "A deep answer costs ₹99. Pay once and ask.", "deep_required": True,
                                             "price": plans.DEEP_PRICE})
        elif not reserve(email):
            return common.response(429, {"error": f"You've used this month's {monthly_limit()} questions. They renew next "
                                                  "month, or ask with a deep answer.",
                                         "used": usage(email), "limit": monthly_limit()})
        job_id = secrets.token_urlsafe(12)
        now = common.now_utc()
        common.alerts_table().put_item(Item={
            "pk": f"chatjob#{job_id}", "sk": "job", "email": email, "status": "queued", "stage": "Queued",
            "question": question, "chart_id": chart_id or None, "chart_name": chart_name,
            "birth": json.dumps(birth) if birth else None, "horary_number": number,
            "place": json.dumps(place) if place else None, "month": month, "mode": mode, "created_at": now.isoformat(),
            "asked_at": now.isoformat(), "ttl": int(time.time()) + JOB_TTL_DAYS * 86400,
        })
        try:
            boto3.client("lambda").invoke(FunctionName=os.environ["CHAT_WORKER_FUNCTION"], InvocationType="Event",
                                          Payload=json.dumps({"job_id": job_id}).encode())
        except Exception:  # noqa: BLE001 - the details go to the logs, never to the browser
            common.log.exception("chat worker invoke failed")
            give_back(email, month, mode)
            common.alerts_table().update_item(Key={"pk": f"chatjob#{job_id}", "sk": "job"},
                                              UpdateExpression="SET #s = :e, #er = :m",
                                              ExpressionAttributeNames={"#s": "status", "#er": "error"},
                                              ExpressionAttributeValues={":e": "error", ":m": "The answer service was busy. "
                                                                         "This question was not counted."})
            return common.response(503, {"error": "The answer service is busy. Please try again in a minute."})
        activity.audit("chat_ask", email, chart_id or None, common.client_ip(event), mode=mode)
        return common.response(202, {"job_id": job_id, "used": usage(email), "mode": mode,
                                     "limit": None if auth.is_admin(email) else monthly_limit(),
                                     "deep_credits": plans.get_plan(email).get("deep_credits", 0)})

    return common.response(404, {"error": "Not found."})
