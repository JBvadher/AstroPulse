"""Signed-in user's own data ("My account").

GET    /api/me                       -> email, is_admin, charts
GET    /api/me/charts/{id}           -> full blueprint for one chart
PATCH  /api/me/charts/{id}           -> {name?, min_severity?, status?: active|paused, date?, time?, place?, latitude?, longitude?, ayanamsa?,
                                         context?: {relationship?, work?, familiarity?, interests?: [...]} | null}
DELETE /api/me/charts/{id}
POST   /api/me/email/start {new_email}        -> emails a code to the new address
POST   /api/me/email/verify {new_email, code} -> moves every chart to the new address
"""
from __future__ import annotations

import json

from boto3.dynamodb.conditions import Key

from . import activity, auth, common, plans
from .charts import blueprint_response, natal_from_birth

SUMMARY_FIELDS = ("user_id", "name", "birth", "status", "min_severity", "created_at", "confirmed_at",
                  "last_alert_at", "alerts_sent", "context")

# Optional context the person tells us about themselves (AP-10). It picks examples and hides advice that doesn't apply;
# it never changes a calculation. Only these values are stored, so nothing free-form or sensitive slips in.
CONTEXT_CHOICES = {
    "relationship": {"single", "partnered", "married", "separated", "widowed", "private"},
    "work": {"employed", "business", "studying", "seeking", "retired", "other"},
    "familiarity": {"new", "some", "expert"},
}
INTERESTS = {"career", "money", "love", "health", "family", "learning"}


def clean_context(raw) -> dict | None:
    """The validated context, or None to clear it. Raises ValueError for anything outside the fixed choices."""
    if raw is None or raw == {}:
        return None
    if not isinstance(raw, dict):
        raise ValueError("context must be an object")
    out: dict = {}
    for key, value in raw.items():
        if key in CONTEXT_CHOICES:
            if value in (None, ""):
                continue
            if value not in CONTEXT_CHOICES[key]:
                raise ValueError(f"context.{key} must be one of {', '.join(sorted(CONTEXT_CHOICES[key]))}")
            out[key] = value
        elif key == "interests":
            if not isinstance(value, list) or any(v not in INTERESTS for v in value):
                raise ValueError(f"context.interests must be a list from {', '.join(sorted(INTERESTS))}")
            if value:
                out[key] = sorted(set(value))
        else:
            raise ValueError(f"unknown context field {key}")
    return out or None


def charts_for(email: str) -> list[dict]:
    items = common.users_table().query(IndexName="EmailIndex", KeyConditionExpression=Key("email").eq(email))["Items"]
    return [summary(i) for i in sorted(items, key=lambda i: i.get("created_at", ""))]


def summary(item: dict) -> dict:
    out = {k: item.get(k) for k in SUMMARY_FIELDS if item.get(k) is not None}
    if "natal_json" in item:
        try:
            n = json.loads(item["natal_json"])
            out["lagna"] = n["lagna"]["sign"]
            out["moon"] = f"{n['planets']['Moon']['sign']} ({n['planets']['Moon']['nakshatra']['name']})"
        except (KeyError, ValueError):
            pass
    return json.loads(json.dumps(out, default=common.json_default))


def _own_chart(email: str, chart_id: str) -> dict | None:
    item = common.users_table().get_item(Key={"user_id": chart_id}).get("Item")
    return item if item and item.get("email") == email else None


def handler(event, _context):
    session, err = auth.require_session(event)
    if err:
        return err
    email = session["email"]
    ip = common.client_ip(event)
    method = event.get("requestContext", {}).get("http", {}).get("method", "GET").upper()
    path = event.get("rawPath", "").rstrip("/")
    parts = path.split("/")  # ['', 'api', 'me', ...]

    if path == "/api/me" and method == "GET":
        return common.response(200, {"email": email, "is_admin": auth.is_admin(email), "charts": charts_for(email),
                                     "plan": plans.get_plan(email)})

    if len(parts) == 5 and parts[3] == "charts":
        chart = _own_chart(email, parts[4])
        if not chart:
            return common.response(404, {"error": "Chart not found."})
        if method == "GET":
            natal = json.loads(chart["natal_json"])
            return common.response(200, {"chart": summary(chart), **blueprint_response(natal, common.now_utc(), plans.level_of(email))})
        if method == "DELETE":
            common.users_table().delete_item(Key={"user_id": chart["user_id"]})
            activity.audit("chart_deleted", email, chart["user_id"], ip)
            return common.response(200, {"ok": True})
        if method == "PATCH":
            return _update_chart(chart, event, email, ip)

    if path == "/api/me/email/start" and method == "POST":
        data = common.parse_json_body(event)
        new = str(data.get("new_email", "")).strip().lower()
        if not common.EMAIL_RE.match(new) or new == email:
            return common.response(400, {"error": "Enter a different, valid email address."})
        if auth.is_reviewer(email) or auth.is_reviewer(new):
            return common.response(403, {"error": "The test account's email can't be changed."})
        if common.rate_limited(f"otp#{new}", 5) or common.rate_limited(f"email-change#{email}", 5):
            return common.response(429, {"error": "Too many attempts. Please wait a while."})
        try:
            auth.issue_code(new, "change", ip, {"old_email": email})
        except Exception:  # noqa: BLE001
            common.log.exception("email change code failed")
            return common.response(502, {"error": "We couldn't send a code to that address."})
        return common.response(200, {"ok": True, "message": f"We sent a code to {new}."})

    if path == "/api/me/email/verify" and method == "POST":
        data = common.parse_json_body(event)
        new = str(data.get("new_email", "")).strip().lower()
        if not common.EMAIL_RE.match(new):
            return common.response(400, {"error": "Enter a valid email address."})
        if auth.too_many_failures(new):
            return common.response(429, {"error": "Too many wrong codes. Please try again later."})
        item = auth.check_code(new, "change", str(data.get("code", "")))
        if not item or item.get("old_email") != email:
            auth.record_failure(new)
            return common.response(400, {"error": "That code is wrong or expired."})
        users = common.users_table()
        moved = 0
        for c in users.query(IndexName="EmailIndex", KeyConditionExpression=Key("email").eq(email))["Items"]:
            users.update_item(Key={"user_id": c["user_id"]}, UpdateExpression="SET email = :e",
                              ExpressionAttributeValues={":e": new})
            moved += 1
        common.alerts_table().update_item(Key=session["_key"], UpdateExpression="SET email = :e",
                                          ExpressionAttributeValues={":e": new})
        try:
            plans.move_account(email, new)  # the plan, chat history and devices follow the address
        except Exception:  # noqa: BLE001 - the charts and session already moved; log and let support fix the rest
            common.log.exception("moving the plan to the new email failed")
        activity.audit("email_changed", new, ip=ip, old_email=email, charts=moved)
        return common.response(200, {"ok": True, "email": new, "is_admin": auth.is_admin(new), "charts": charts_for(new)})

    return common.response(404, {"error": "Not found"})


def _update_chart(chart: dict, event: dict, email: str, ip: str):
    try:
        data = common.parse_json_body(event)
    except ValueError as exc:
        return common.response(400, {"error": str(exc)})
    sets, vals, names = [], {}, {}
    if "name" in data:
        sets.append("#nm = :nm")
        names["#nm"] = "name"
        vals[":nm"] = str(data["name"] or "")[:80]
    if "min_severity" in data:
        try:
            ms = int(data["min_severity"])
            assert 1 <= ms <= 10
        except (TypeError, ValueError, AssertionError):
            return common.response(400, {"error": "min_severity must be 1–10"})
        sets.append("min_severity = :ms")
        vals[":ms"] = ms
    if "status" in data:
        if data["status"] not in ("active", "paused"):
            return common.response(400, {"error": "status must be active or paused"})
        if data["status"] == "active" and not plans.at_least(email, "basic"):
            return common.response(402, {"error": "Alerts are part of the ₹51 plan.", "need": "basic"})
        sets.append("#s = :s")
        names["#s"] = "status"
        vals[":s"] = data["status"]
        # Switching alerts off is an opt-out we keep: buying a plan later must not switch them back on by itself.
        sets.append("alerts_opt_out = :o")
        vals[":o"] = data["status"] == "paused"
    if "context" in data:
        try:
            ctx = clean_context(data["context"])
        except ValueError as exc:
            return common.response(400, {"error": str(exc)})
        sets.append("#ctx = :ctx")
        names["#ctx"] = "context"
        vals[":ctx"] = ctx
    birth_keys = {"date", "time", "place", "latitude", "longitude", "ayanamsa", "timezone"}
    if birth_keys & set(data):
        merged = {**{k: v for k, v in chart["birth"].items()}, **{k: data[k] for k in birth_keys & set(data)}}
        if {"latitude", "longitude"} & set(data) and "timezone" not in data:
            merged["timezone"] = None
        if "place" in data and "latitude" not in data:
            merged["latitude"] = merged["longitude"] = None
        merged["email"] = email
        merged["name"] = data.get("name", chart.get("name"))
        try:
            inp = common.resolve_location(common.validate_birth_input(merged, require_email=False))
        except ValueError as exc:
            return common.response(400, {"error": str(exc)})
        natal = natal_from_birth(inp)
        sets += ["birth = :b", "natal_json = :n", "engine_version = :v"]
        vals.update({":b": json.loads(json.dumps(inp), parse_float=str),
                     ":n": json.dumps(natal, separators=(",", ":")), ":v": natal["engine_version"]})
    if not sets:
        return common.response(400, {"error": "Nothing to update."})
    names_kw = {"ExpressionAttributeNames": names} if names else {}
    item = common.users_table().update_item(Key={"user_id": chart["user_id"]}, UpdateExpression="SET " + ", ".join(sets),
                                            ExpressionAttributeValues=vals, ReturnValues="ALL_NEW", **names_kw)["Attributes"]
    activity.audit("chart_updated", email, chart["user_id"], ip, fields=",".join(sorted(data)))
    return common.response(200, {"chart": summary(item)})
