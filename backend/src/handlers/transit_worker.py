"""Scheduled worker (EventBridge, every 6 hours incl. 00:00 UTC).

For each active user:
  1. Load the cached natal chart (recompute if the engine version changed).
  2. Scan a look-ahead window for events (exact times solved numerically).
  3. Keep events whose alert time has arrived and that were not sent before.
  4. Render one digest (LLM synthesis optional) and send via SES.
  5. Record each sent event for deduplication (with TTL).

The sky-level work (ingresses, stations, eclipses …) is computed once per run
and shared across all users.
"""
from __future__ import annotations

import json
import os
import time
from datetime import datetime, timedelta

from boto3.dynamodb.conditions import Attr, Key

from engine.jyotish_core import ENGINE_VERSION
from engine.synthesizer import render_digest
from engine.transit_scanner import Event, Sky, filter_due, scan_user

from . import activity, common, plans, push
from .charts import natal_from_birth

RUN_INTERVAL = timedelta(hours=float(os.environ.get("RUN_INTERVAL_HOURS", "6")))
LOOKAHEAD = timedelta(days=int(os.environ.get("LOOKAHEAD_DAYS", "16")))
MIN_SEVERITY = int(os.environ.get("MIN_SEVERITY", "5"))
DEDUP_TOLERANCE = timedelta(days=3)
MAX_EVENTS_PER_EMAIL = int(os.environ.get("MAX_EVENTS_PER_EMAIL", "8"))
TIME_BUDGET_SECONDS = int(os.environ.get("TIME_BUDGET_SECONDS", "840"))


def iter_active_users():
    table = common.users_table()
    kwargs = {"FilterExpression": Attr("status").eq("active")}
    while True:
        page = table.scan(**kwargs)
        yield from page.get("Items", [])
        if "LastEvaluatedKey" not in page:
            break
        kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def already_sent(user_id: str, event: Event) -> bool:
    resp = common.alerts_table().query(
        KeyConditionExpression=Key("pk").eq(f"sent#{user_id}") & Key("sk").begins_with(event.base_key + "#"),
        ProjectionExpression="sk",
    )
    for it in resp.get("Items", []):
        try:
            sent_exact = datetime.fromisoformat(it["sk"].rsplit("#", 1)[1])
        except (IndexError, ValueError):
            continue
        if abs(sent_exact - event.exact_dt) <= DEDUP_TOLERANCE:
            return True
    return False


def record_sent(user_id: str, event: Event, message_id: str | None):
    common.alerts_table().put_item(Item={
        "pk": f"sent#{user_id}",
        "sk": f"{event.base_key}#{event.exact_utc}",
        "title": event.title,
        "severity": event.severity,
        "sent_at": common.now_utc().isoformat(),
        "message_id": message_id or "",
        "ttl": int((event.exact_dt + timedelta(days=120)).timestamp()),
    })


def load_natal(user: dict) -> dict:
    natal = json.loads(user["natal_json"])
    if natal.get("engine_version") != ENGINE_VERSION:
        birth = {k: (float(v) if k in ("latitude", "longitude") else v) for k, v in user["birth"].items()}
        natal = natal_from_birth(birth)
        common.users_table().update_item(
            Key={"user_id": user["user_id"]},
            UpdateExpression="SET natal_json = :n, engine_version = :v",
            ExpressionAttributeValues={":n": json.dumps(natal, separators=(",", ":")), ":v": ENGINE_VERSION},
        )
    return natal


def process_user(user: dict, skies: dict, now: datetime) -> dict:
    natal = load_natal(user)
    ay = natal.get("ayanamsa", "lahiri")
    if ay not in skies:
        skies[ay] = Sky(now - timedelta(hours=36), now + LOOKAHEAD, ay)
    events = scan_user(natal, skies[ay], user["user_id"])
    min_sev = int(user.get("min_severity", MIN_SEVERITY))
    due = filter_due(events, now, RUN_INTERVAL, min_sev)
    fresh = [e for e in due if not already_sent(user["user_id"], e)]
    if not fresh:
        return {"user": user["user_id"], "sent": 0}
    fresh.sort(key=lambda e: -e.severity)
    batch = fresh[:MAX_EVENTS_PER_EMAIL]  # remaining ones go out next run
    unsub = common.unsubscribe_url(common.api_base(), user["user_id"], user["token"])
    subject, html_body, text, writer = render_digest(natal, batch, unsub)
    msg_id = activity.send_and_log("alert_digest", user["email"], subject, html_body, text, unsub,
                                   user_id=user["user_id"], events=batch, writer=writer)
    for e in batch:
        record_sent(user["user_id"], e, msg_id)
    try:
        top = batch[0]
        more = f" (+{len(batch) - 1} more)" if len(batch) > 1 else ""
        push.send(user["email"], top.title + more, (top.summary or "")[:200], "./#/account")
    except Exception:  # noqa: BLE001 - push is a bonus; the email already went out
        common.log.exception("push failed")
    common.users_table().update_item(
        Key={"user_id": user["user_id"]},
        UpdateExpression="SET last_alert_at = :t ADD alerts_sent :n",
        ExpressionAttributeValues={":t": common.now_utc().isoformat(), ":n": len(batch)},
    )
    return {"user": user["user_id"], "sent": len(batch), "writer": writer}


def send_pro_reminders(now: datetime) -> int:
    from engine.email_templates import renewal_email
    sent = 0
    for r in plans.due_reminders(now.date()):
        until = datetime.fromisoformat(r["until"]).strftime("%-d %B %Y")
        subject, page = renewal_email(until)
        text = (f"Your Astro Pulse Pro pass ends on {until}. It doesn't renew by itself. "
                f"Add another month at https://jbvadher.github.io/AstroPulse/#/plans")
        activity.send_and_log("pro_reminder", r["email"], subject, page, text, store_html=False)
        sent += 1
    return sent


def handler(event, context):
    started = time.time()
    started_at = now = common.now_utc()
    if isinstance(event, dict) and event.get("now"):  # manual backfill / testing
        now = datetime.fromisoformat(event["now"])
    skies: dict = {}
    stats = {"users": 0, "emails": 0, "events": 0, "errors": 0, "deferred": 0}
    errors: list[str] = []
    paid: dict[str, bool] = {}
    for user in iter_active_users():
        email = user.get("email", "")
        if email not in paid:
            paid[email] = plans.at_least(email, "basic")
        if not paid[email]:
            stats["skipped_free"] = stats.get("skipped_free", 0) + 1
            continue
        if time.time() - started > TIME_BUDGET_SECONDS:
            stats["deferred"] += 1  # picked up next run; events stay "due" for 36h
            continue
        stats["users"] += 1
        try:
            r = process_user(user, skies, now)
            if r["sent"]:
                stats["emails"] += 1
                stats["events"] += r["sent"]
        except Exception as exc:  # noqa: BLE001 - one bad user must not stop the batch
            stats["errors"] += 1
            errors.append(f"{user.get('user_id')}: {type(exc).__name__}: {str(exc)[:200]}")
            common.log.exception("failed processing user %s", user.get("user_id"))
    try:
        stats["pro_reminders"] = send_pro_reminders(now)
    except Exception:  # noqa: BLE001 - reminders must never break the alert run
        common.log.exception("pro reminders failed")
    common.log.info("transit run %s", json.dumps(stats))
    if now != started_at:
        stats["as_of"] = now.isoformat()
    activity.log_run(stats, started_at.isoformat(), time.time() - started, errors)
    return stats
