"""Admin panel API (session email must be in ADMIN_EMAILS).

GET  /api/admin/overview            KPIs, 30-day series, SES account status, recent runs
GET  /api/admin/subscribers         every chart with status and delivery stats, plus every person (account) with
                                    their plan, including people who paid or logged in but saved no chart
GET  /api/admin/subscribers/{id}    one chart: details, email history, upcoming alerts
GET  /api/admin/charts/{id}         read-only preview of one saved chart with all readings (audited)
GET  /api/admin/emails?days=7       email log (kind, recipient, subject, events, status, delivery feedback)
GET  /api/admin/email?pk=&sk=       one logged email incl. the exact HTML that was sent
GET  /api/admin/audit?days=7        signups, logins, confirmations, changes, unsubscribes, bounces, errors
GET  /api/admin/runs                last 60 transit-worker runs
GET  /api/admin/chats?days=30       chat answers with model, tokens and AWS cost, plus totals
POST /api/admin/run-worker          trigger a worker run now
GET  /api/admin/access              everyone (unique emails) with their plan, plus the free-access list
POST /api/admin/access {emails, free, days?, reason?}  give or remove free full access (friends and family);
                                    optional end date (days) and reason, both kept in the audit log
"""
from __future__ import annotations

import base64
import gzip
import json
import os
from collections import Counter
from datetime import timedelta

from boto3.dynamodb.conditions import Attr, Key

from . import activity, auth, common, plans
from .account import summary
from .charts import blueprint_response, upcoming_events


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


def _alerts_query(pk: str) -> list[dict]:
    t = common.alerts_table()
    kw = {"KeyConditionExpression": Key("pk").eq(pk)}
    items = []
    while True:
        page = t.query(**kw)
        items += page.get("Items", [])
        if "LastEvaluatedKey" not in page:
            return items
        kw["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def _billing_records() -> tuple[dict[str, dict], dict[str, list[dict]]]:
    """Every stored plan record by email (paid, gifted or holding chat credits) and every applied payment by email."""
    t = common.alerts_table()
    kw = {"FilterExpression": (Attr("pk").begins_with("plan#") & Attr("sk").eq("plan"))
                              | (Attr("pk").begins_with("payment#") & Attr("sk").eq("payment"))}
    plans_by, pays_by = {}, {}
    while True:
        page = t.scan(**kw)
        for i in page.get("Items", []):
            if i["sk"] == "plan":
                plans_by[i["pk"][len("plan#"):]] = i
            elif i.get("email"):
                pays_by.setdefault(str(i["email"]).lower(), []).append(
                    {"id": i["pk"][len("payment#"):], "plan": i.get("plan"), "amount": i.get("amount"), "via": i.get("via"),
                     "at": i.get("at"), "refunded": bool(i.get("refunded_at")), "amount_refunded": i.get("amount_refunded")})
        if "LastEvaluatedKey" not in page:
            return plans_by, pays_by
        kw["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def _plan_state(p: dict, item: dict) -> str:
    """One word for the admin: admin, comp (free access), pro (pass running), pro_ended (pass ran out; Plus stays, as
    every Pro purchase includes Plus), plus (one-time), free."""
    if p.get("admin"):
        return "admin"
    if p.get("comp"):
        return "comp"
    if p["level"] == "premium":
        return "pro"
    if item.get("premium_until"):
        return "pro_ended"
    return "plus" if p["level"] == "basic" else "free"


def people(backfill_days: int = 60) -> list[dict]:
    """One row per person: everyone who saved a chart, logged in, paid or was given free access.
    Charts alone miss people who paid or logged in without saving a chart, so this also reads the people index,
    every plan record and (for accounts from before the index existed) logins and payments in the audit log."""
    users = _scan_users("email, #s, #n")
    charts = Counter(u["email"] for u in users if u.get("email"))
    alerts_on = Counter(u["email"] for u in users if u.get("email") and u.get("status") == "active")
    names: dict[str, str] = {}
    for u in users:
        if u.get("email") and u.get("name") and u["email"] not in names:
            names[u["email"]] = u["name"]
    seen: dict[str, dict] = {}

    def note(email: str, at: str | None, **extra):
        email = (email or "").strip().lower()
        if not email:
            return
        row = seen.setdefault(email, {})
        if at:
            row["first_seen"] = min(row.get("first_seen") or at, at)
            row["last_seen"] = max(row.get("last_seen") or at, at)
        for k, v in extra.items():
            if v is not None:
                row[k] = v

    for item in _alerts_query(common.PEOPLE_PK):
        note(item["sk"], item.get("first_seen"), logins=int(item.get("logins", 0) or 0) or None)
        note(item["sk"], item.get("last_seen"))
    for pk in activity.date_keys(backfill_days, "audit"):
        for r in _query_all(pk):
            if r.get("kind") in ("login", "payment", "signup") and r.get("email"):
                note(r["email"], str(r.get("sk", "")).split("#")[0] or None)
    plan_items, payments = _billing_records()
    comps = set(plans.comp_emails())
    out = []
    for email in sorted(set(charts) | comps | set(seen) | set(plan_items) | set(payments)):
        item = plan_items.get(email, {})
        if auth.is_admin(email):
            p = {"level": "premium", "basic": True, "premium_until": None, "admin": True}
        else:
            p = plans.plan_from_item(item)
        row = seen.get(email, {})
        pays = sorted(payments.get(email, []), key=lambda x: x.get("at") or "", reverse=True)
        out.append({"email": email, "name": names.get(email), "charts": charts.get(email, 0),
                    "alerts_on": alerts_on.get(email, 0), "level": p["level"], "state": _plan_state(p, item),
                    "comp": bool(p.get("comp")), "comp_until": item.get("comp_until"), "comp_reason": item.get("comp_reason"),
                    "admin": bool(p.get("admin")), "premium_until": item.get("premium_until"), "basic": p.get("basic"),
                    "payments": len(pays), "last_payment": pays[0] if pays else None,
                    "first_seen": row.get("first_seen"), "last_seen": row.get("last_seen"), "logins": row.get("logins")})
    out.sort(key=lambda r: (r.get("last_seen") or ""), reverse=True)
    return json.loads(json.dumps(out, default=common.json_default))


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
        return common.response(200, {"people": people()})

    if path == "/api/admin/access" and method == "POST":
        data = common.parse_json_body(event)
        emails = [str(e).strip().lower() for e in (data.get("emails") or []) if str(e).strip()]
        bad = [e for e in emails if not common.EMAIL_RE.match(e)]
        if not emails or bad or len(emails) > 200:
            return common.response(400, {"error": f"Check these emails: {', '.join(bad[:5])}" if bad else "Add at least one email."})
        try:
            days = int(data["days"]) if data.get("days") not in (None, "", 0, "0") else None
            assert days is None or 1 <= days <= 3650
        except (TypeError, ValueError, AssertionError):
            return common.response(400, {"error": "Days must be a number from 1 to 3650, or empty for no end date."})
        for e in emails:
            plans.set_comp(e, bool(data.get("free", True)), session["email"], days=days, reason=data.get("reason"))
        return common.response(200, {"ok": True, "changed": len(emails)})

    if path == "/api/admin/subscribers":
        users = _scan_users("user_id, email, #n, #s, created_at, confirmed_at, birth, min_severity, alerts_sent, "
                            "last_alert_at, unsubscribed_at, bounce_reason")
        users.sort(key=lambda u: u.get("created_at", ""), reverse=True)
        return common.response(200, {"subscribers": json.loads(json.dumps(users, default=common.json_default)),
                                     "people": people()})

    if path.startswith("/api/admin/charts/"):
        # Read-only preview of one person's saved chart, exactly as they see it, for support. Audited; changes nothing.
        uid = path.rsplit("/", 1)[1]
        item = common.users_table().get_item(Key={"user_id": uid}).get("Item")
        if not item:
            return common.response(404, {"error": "Not found"})
        activity.audit("admin_viewed_chart", session["email"], uid, common.client_ip(event), owner=item.get("email"))
        natal = json.loads(item["natal_json"])
        return common.response(200, {"chart": summary(item), "owner": item.get("email"), "read_only": True,
                                     **blueprint_response(natal, common.now_utc(), "premium")})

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

