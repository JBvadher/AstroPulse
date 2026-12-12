"""Admin panel API (session email must be in ADMIN_EMAILS).

GET  /api/admin/overview            KPIs, 30-day series, SES account status, recent runs
GET  /api/admin/subscribers         every chart with status and delivery stats
GET  /api/admin/subscribers/{id}    one chart: details, email history, upcoming alerts
GET  /api/admin/emails?days=7       email log (kind, recipient, subject, events, status, delivery feedback)
GET  /api/admin/email?pk=&sk=       one logged email incl. the exact HTML that was sent
GET  /api/admin/audit?days=7        signups, logins, confirmations, changes, unsubscribes, bounces, errors
GET  /api/admin/runs                last 60 transit-worker runs
GET  /api/admin/chats?days=30       chat answers with model, tokens and AWS cost, plus totals
POST /api/admin/run-worker          trigger a worker run now
GET  /api/admin/access              everyone (unique emails) with their plan, plus the free-access list
POST /api/admin/access {emails, free}  give or remove free full access (friends and family)
"""
from __future__ import annotations

import base64
import gzip
import json
import os
from collections import Counter
from datetime import timedelta

from boto3.dynamodb.conditions import Key

from . import activity, auth, common, plans
from .account import summary
from .charts import upcoming_events


def _admin(event):
    s, err = auth.require_session(event)
    if err:
        return None, err
    if not auth.is_admin(s["email"]):
        return None, common.response(403, {"error": "Admins only."})
    return s, None


def _scan_users(projection: str | None = None) -> list[dict]:
    t = common.users_table()
    kw = {}
    if projection:
        kw["ProjectionExpression"] = projection
        kw["ExpressionAttributeNames"] = {"#s": "status", "#n": "name"}
    items = []
    while True:
        page = t.scan(**kw)
        items += page.get("Items", [])
        if "LastEvaluatedKey" not in page:
            return items
        kw["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def _query_all(pk: str, limit: int | None = None, newest_first: bool = True) -> list[dict]:
    t = activity.logs_table()
    kw = {"KeyConditionExpression": Key("pk").eq(pk), "ScanIndexForward": not newest_first}
    items = []
    while True:
        page = t.query(**kw)
        items += page.get("Items", [])
        if limit and len(items) >= limit:
            return items[:limit]
        if "LastEvaluatedKey" not in page:
            return items
        kw["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def _days(event, default=7, maximum=90) -> int:
    try:
        return max(1, min(maximum, int(common.query_params(event).get("days", default))))
    except ValueError:
        return default


def _strip_html(items):
    for i in items:
        i.pop("html_gz", None)
        i.pop("ttl", None)
    return items


def chats(days: int) -> dict:
    """Every chat message answered in the last `days` days, with what it cost (AWS list prices, USD)."""
    rows = []
    for pk in activity.date_keys(days, "chatlog"):
        rows += _query_all(pk)
    rows = _strip_html(rows)
    rows.sort(key=lambda r: r.get("sk", ""), reverse=True)

    def usd(r) -> float:
        try:
            return float(r.get("cost_usd") or 0)
        except (TypeError, ValueError):
            return 0.0

    by_mode: dict[str, dict] = {}
    for r in rows:
        m = by_mode.setdefault(r.get("mode") or "standard", {"messages": 0, "usd": 0.0})
        m["messages"] += 1
        m["usd"] += usd(r)
    total = sum(usd(r) for r in rows)
    parts = sum(int(r.get("parts") or 1) for r in rows)
    return {
        "totals": {"messages": len(rows), "questions": parts, "usd": round(total, 4),
                   "usd_per_message": round(total / len(rows), 4) if rows else 0,
                   "usd_per_question": round(total / parts, 4) if parts else 0,
                   "engine_only": sum(1 for r in rows if r.get("engine_only")),
                   "by_mode": {k: {"messages": v["messages"], "usd": round(v["usd"], 4)} for k, v in by_mode.items()}},
        "chats": json.loads(json.dumps(rows[:500], default=common.json_default)),
    }


def overview():
    users = _scan_users("user_id, email, #s, created_at, confirmed_at, alerts_sent, last_alert_at, birth, #n")
    status = Counter(u.get("status", "unknown") for u in users)
    emails = {u["email"] for u in users}
    today = common.now_utc().date()
    signups = Counter((u.get("created_at") or "")[:10] for u in users)
    series = []
    email_kinds = Counter()
    email_status = Counter()
    for i in range(30):
        d = (today - timedelta(days=i)).isoformat()
        rows = _query_all(f"email#{d}")
        email_kinds.update(r.get("kind", "?") for r in rows)
        email_status.update(r.get("status", "?") for r in rows)
        series.append({"date": d, "signups": signups.get(d, 0), "emails": len(rows),
                       "alerts": sum(1 for r in rows if r.get("kind") == "alert_digest"),
                       "failed": sum(1 for r in rows if r.get("status") in ("failed", "bounced", "complaint", "rejected"))})
    runs = _strip_html(_query_all("run", limit=10))
    ses = {}
    try:
        import boto3
        acct = boto3.client("sesv2").get_account()
        ses = {"production_access": acct.get("ProductionAccessEnabled"), "sending_enabled": acct.get("SendingEnabled"),
               "quota_24h": acct.get("SendQuota", {}).get("Max24HourSend"),
               "sent_last_24h": acct.get("SendQuota", {}).get("SentLast24Hours"),
               "max_rate": acct.get("SendQuota", {}).get("MaxSendRate"),
               "enforcement": acct.get("EnforcementStatus")}
    except Exception as exc:  # noqa: BLE001
        ses = {"error": str(exc)[:200]}
    places = Counter(((u.get("birth") or {}).get("place") or "unknown").split(",")[-1].strip() for u in users)
    return {
        "totals": {"charts": len(users), "unique_emails": len(emails), "by_status": dict(status),
                   "alerts_sent_all_time": sum(int(u.get("alerts_sent", 0)) for u in users)},
        "series_30d": list(reversed(series)),
        "emails_30d": {"by_kind": dict(email_kinds), "by_status": dict(email_status)},
        "top_countries": places.most_common(10),
        "recent_runs": runs,
        "ses": ses,
        "config": {"min_severity_default": int(os.environ.get("MIN_SEVERITY", "5")),
                   "llm_provider": os.environ.get("LLM_PROVIDER", "none"),
                   "admins": sorted(auth.admin_emails())},
    }


def handler(event, _context):
    session, err = _admin(event)
    if err:
        return err
    method = event.get("requestContext", {}).get("http", {}).get("method", "GET").upper()
    path = event.get("rawPath", "").rstrip("/")
    q = common.query_params(event)

    if path == "/api/admin/overview":
        return common.response(200, overview())

    if path == "/api/admin/access" and method == "GET":
        users = _scan_users("email, #s, #n")
        charts = Counter(u["email"] for u in users if u.get("email"))
        comps = set(plans.comp_emails())
        people = []
        for email in sorted(set(charts) | comps):
            p = plans.get_plan(email)
            people.append({"email": email, "charts": charts.get(email, 0), "level": p["level"], "comp": email in comps,
                           "admin": bool(p.get("admin")), "premium_until": p.get("premium_until"), "basic": p.get("basic")})
        return common.response(200, {"people": people})

    if path == "/api/admin/access" and method == "POST":
        data = common.parse_json_body(event)
        emails = [str(e).strip().lower() for e in (data.get("emails") or []) if str(e).strip()]
        bad = [e for e in emails if not common.EMAIL_RE.match(e)]
        if not emails or bad or len(emails) > 200:
            return common.response(400, {"error": f"Check these emails: {', '.join(bad[:5])}" if bad else "Add at least one email."})
        for e in emails:
            plans.set_comp(e, bool(data.get("free", True)), session["email"])
        return common.response(200, {"ok": True, "changed": len(emails)})

    if path == "/api/admin/subscribers":
        users = _scan_users("user_id, email, #n, #s, created_at, confirmed_at, birth, min_severity, alerts_sent, "
                            "last_alert_at, unsubscribed_at, bounce_reason")
        users.sort(key=lambda u: u.get("created_at", ""), reverse=True)
        return common.response(200, {"subscribers": json.loads(json.dumps(users, default=common.json_default))})

    if path.startswith("/api/admin/subscribers/"):
        uid = path.rsplit("/", 1)[1]
        item = common.users_table().get_item(Key={"user_id": uid}).get("Item")
        if not item:
            return common.response(404, {"error": "Not found"})
        natal = json.loads(item["natal_json"])
        history = _strip_html(_query_all(f"uemail#{uid}", limit=200))
        ups = upcoming_events(natal, common.now_utc(), days=30, min_severity=int(item.get("min_severity", 5)))
        return common.response(200, {
            "subscriber": {**summary(item), "email": item["email"], "source_ip": item.get("source_ip"),
                           "engine_version": item.get("engine_version")},
            "natal": {"lagna": natal["lagna"]["formatted"], "moon": natal["planets"]["Moon"]["formatted"],
                      "moon_nakshatra": natal["planets"]["Moon"]["nakshatra"]["name"],
                      "timezone": natal["birth"]["timezone"], "warnings": natal.get("warnings", [])},
            "email_history": json.loads(json.dumps(history, default=common.json_default)),
            "upcoming_alerts_30d": [e.to_dict() for e in ups],
        })

    if path == "/api/admin/emails":
        rows = []
        for pk in activity.date_keys(_days(event), "email"):
            rows += _query_all(pk)
        kind = q.get("kind")
        if kind:
            rows = [r for r in rows if r.get("kind") == kind]
        return common.response(200, {"emails": json.loads(json.dumps(_strip_html(rows), default=common.json_default))})

    if path == "/api/admin/email":
        it = activity.logs_table().get_item(Key={"pk": q.get("pk", ""), "sk": q.get("sk", "")}).get("Item")
        if not it or not str(it.get("pk", "")).startswith("email#"):
            return common.response(404, {"error": "Not found"})
        html_body = gzip.decompress(base64.b64decode(it["html_gz"])).decode() if it.get("html_gz") else None
        it.pop("html_gz", None)
        return common.response(200, {"email": json.loads(json.dumps(it, default=common.json_default)), "html": html_body})

    if path == "/api/admin/audit":
        rows = []
        for pk in activity.date_keys(_days(event), "audit"):
            rows += _query_all(pk)
        return common.response(200, {"audit": json.loads(json.dumps(_strip_html(rows), default=common.json_default))})

    if path == "/api/admin/runs":
        return common.response(200, {"runs": json.loads(json.dumps(_strip_html(_query_all("run", limit=60)), default=common.json_default))})

    if path == "/api/admin/chats":
        return common.response(200, chats(_days(event, default=30)))

    if path == "/api/admin/run-worker" and method == "POST":
        import boto3
        fn = os.environ.get("WORKER_FUNCTION_NAME")
        if not fn:
            return common.response(500, {"error": "Worker function not configured"})
        boto3.client("lambda").invoke(FunctionName=fn, InvocationType="Event", Payload=b"{}")
        activity.audit("worker_triggered", session["email"], ip=common.client_ip(event))
        return common.response(202, {"ok": True, "message": "Worker started. Refresh runs in a minute."})

    return common.response(404, {"error": "Not found"})

