"""POST /api/register-chart – compute the Natal Blueprint, save it to the signed-in account and, for the account's
first chart (or when alerts are on), email the welcome dossier. The site calls this every time a signed-in person
reveals a chart, so charts are saved without an extra step. When the account is full the chart is still returned,
with saved=false.

POST /api/preview-chart – same computation without storing or emailing.
GET  /api/sky – current sidereal positions (no personal data).
"""
from __future__ import annotations

import json
import os
import uuid

from boto3.dynamodb.conditions import Key

from engine import ephemeris as eph
from engine.synthesizer import render_welcome
from engine.transit_scanner import Event
from engine.jyotish_core import fmt_lon, nakshatra_info

from . import activity, auth, common, plans
from .charts import blueprint_response, natal_from_birth

IP_LIMIT_PER_HOUR = int(os.environ.get("REGISTER_IP_LIMIT_PER_HOUR", "60"))  # mobile networks share addresses
EMAIL_LIMIT_PER_HOUR = 30  # charts revealed per account per hour
WELCOME_EMAILS_PER_HOUR = 4
PREVIEW_IP_LIMIT_PER_HOUR = int(os.environ.get("PREVIEW_IP_LIMIT_PER_HOUR", "60"))
MAX_CHARTS_PER_EMAIL = int(os.environ.get("MAX_CHARTS_PER_EMAIL", "5"))


def _bad(msg: str, status: int = 400):
    return common.response(status, {"error": msg})


def handler(event, _context):
    ip = common.client_ip(event)
    if common.rate_limited(f"register#{ip}", IP_LIMIT_PER_HOUR):
        return _bad("Too many registrations from this address. Please try again later.", 429)
    session, err = auth.require_session(event)
    if err:
        return err
    if common.rate_limited(f"register-email#{session['email']}", EMAIL_LIMIT_PER_HOUR):
        return _bad("You've read a lot of charts in the last hour. Please try again in a little while.", 429)
    level = plans.level_of(session["email"])
    alerts_on = level != "free"
    try:
        body = common.parse_json_body(event)
        body["email"] = session["email"]  # alerts always go to the address you logged in with
        inp = common.validate_birth_input(body, require_email=True)
        inp = common.resolve_location(inp)
    except ValueError as exc:
        return _bad(str(exc))
    # A signed-in user proved they own their address, so their charts skip the confirmation email.
    verified = bool(session and session["email"] == inp["email"])

    users = common.users_table()
    existing = users.query(IndexName="EmailIndex", KeyConditionExpression=Key("email").eq(inp["email"]),
                           ProjectionExpression="user_id, birth, #s, #t", ExpressionAttributeNames={"#s": "status", "#t": "token"})["Items"]
    same = next((u for u in existing if u.get("status") != "unsubscribed" and _same_birth(u.get("birth", {}), inp)), None)
    active = [u for u in existing if u.get("status") != "unsubscribed"]

    natal = natal_from_birth(inp)
    now = common.now_utc()
    view = blueprint_response(natal, now, level)
    if not same and len(active) >= MAX_CHARTS_PER_EMAIL:
        # Still show the chart; just don't save it.
        return common.response(200, {
            "saved": False, "status": "not_saved", "email_sent": False,
            "message": f"Your account already holds {MAX_CHARTS_PER_EMAIL} charts, so this one is shown but not saved. "
                       "Delete one in My account to save it.",
            **view,
        })
    common.touch_person(inp["email"], "chart")

    if same and verified and same.get("status") != "active" and alerts_on:
        users.update_item(Key={"user_id": same["user_id"]},
                          UpdateExpression="SET #s = :s, confirmed_at = :t, natal_json = :n, engine_version = :v",
                          ExpressionAttributeNames={"#s": "status"},
                          ExpressionAttributeValues={":s": "active", ":t": now.isoformat(), ":v": natal["engine_version"],
                                                     ":n": json.dumps(natal, separators=(",", ":"))})
        activity.audit("chart_confirmed", inp["email"], same["user_id"], ip, via="session")
        same["status"] = "active"
        return common.response(200, {
            "user_id": same["user_id"], "status": "active", "email_sent": False, "saved": True,
            "message": "This chart is now active. Alerts will arrive at your email.", **view,
        })

    if same and (same.get("status") == "active" or not alerts_on):
        if same.get("status") == "pending":
            users.update_item(Key={"user_id": same["user_id"]}, UpdateExpression="SET #s = :s",
                              ExpressionAttributeNames={"#s": "status"}, ExpressionAttributeValues={":s": "paused"})
        # Already confirmed and tracked: show the chart, don't email again.
        return common.response(200, {
            "user_id": same["user_id"], "email_sent": False, "saved": True,
            "status": "active" if alerts_on else "paused",
            "message": "This chart is already saved to your account." + (" Alerts are active." if same.get("status") == "active" else " Turn on alerts from My account."),
            **view,
        })

    if same:  # pending: reuse the record and resend the confirmation email
        user_id, token = same["user_id"], same["token"]
        users.update_item(
            Key={"user_id": user_id},
            UpdateExpression="SET natal_json = :n, engine_version = :v, #nm = :name, resent_at = :t",
            ExpressionAttributeNames={"#nm": "name"},
            ExpressionAttributeValues={":n": json.dumps(natal, separators=(",", ":")), ":v": natal["engine_version"],
                                       ":name": inp["name"] or "", ":t": now.isoformat()},
        )
    else:
        user_id = str(uuid.uuid4())
        token = common.new_token()
        extra = {"confirmed_at": now.isoformat()} if verified else {}
        users.put_item(Item={**extra,
            "user_id": user_id,
            "email": inp["email"],
            "name": inp["name"] or "",
            "birth": json.loads(json.dumps(inp), parse_float=str),
            "natal_json": json.dumps(natal, separators=(",", ":")),
            "engine_version": natal["engine_version"],
            "status": ("active" if alerts_on else "paused") if verified else "pending",
            "token": token,
            "created_at": now.isoformat(),
            "source_ip": ip,
        })
        activity.audit("signup", inp["email"], user_id, ip, place=inp.get("place"), verified=verified)

    # The welcome dossier goes out for the account's first chart, when alerts are on for this one, or to confirm an
    # address; other charts (family and friends read by a free account) are saved quietly.
    want_email = bool(not verified or not active or alerts_on)
    if not want_email or common.rate_limited(f"email#{inp['email']}", WELCOME_EMAILS_PER_HOUR):
        return common.response(201 if not same else 200, {
            "user_id": user_id, "status": ("active" if alerts_on else "paused") if verified else "pending_confirmation",
            "email_sent": False, "resent": False, "saved": True,
            "message": "Chart saved to your account." + (" Alerts are on." if alerts_on else ""),
            **view,
        })
    base = common.api_base(event)
    unsub = common.unsubscribe_url(base, user_id, token)
    conf = common.confirm_url(base, user_id, token)
    upcoming = [Event(**{k: v for k, v in e.items() if k not in ("key", "id", "analysis", "locked")}) for e in view["upcoming"]]
    subject, html_body, text = render_welcome(natal, view["transits"], upcoming, None if verified else conf, unsub,
                                         alerts_on=alerts_on or not verified)
    if verified and not alerts_on:
        email_sent, message = True, "Chart saved to your account. We emailed you its Natal Blueprint. Unlock alerts for ₹51 to hear before every transit."
    elif verified:
        email_sent, message = True, "Chart saved and alerts are active. We emailed you its Natal Blueprint."
    else:
        email_sent, message = True, "Check your inbox (and Spam) and confirm your email to activate transit alerts."
    try:
        activity.send_and_log("welcome", inp["email"], subject, html_body, text, unsub, user_id=user_id,
                              events=upcoming[:8])
    except Exception as exc:  # noqa: BLE001 - registration still succeeds; user sees the chart
        common.log.exception("welcome email failed")
        email_sent = False
        if "not verified" in str(exc).lower():
            message = ("Your chart is saved, but we couldn't email this address yet: the email service is in test mode "
                       "and only sends to approved addresses. Please try again later.")
        else:
            message = "Your chart is saved, but the confirmation email couldn't be sent. Please try again in a few minutes."

    return common.response(201 if not same else 200, {
        "user_id": user_id,
        "status": ("active" if alerts_on else "paused") if verified else "pending_confirmation",
        "email_sent": email_sent,
        "saved": True,
        "resent": bool(same),
        "message": message,
        **view,
    })


def _same_birth(stored: dict, inp: dict) -> bool:
    try:
        return (stored.get("date") == inp["date"] and str(stored.get("time", ""))[:5] == inp["time"][:5]
                and abs(float(stored["latitude"]) - float(inp["latitude"])) < 0.01
                and abs(float(stored["longitude"]) - float(inp["longitude"])) < 0.01
                and stored.get("ayanamsa", "lahiri") == inp["ayanamsa"])
    except (KeyError, TypeError, ValueError):
        return False


def preview_handler(event, _context):
    session, err = auth.require_session(event)
    if err:
        return common.response(401, {"error": "Please log in to see your chart."})
    ip = common.client_ip(event)
    if common.rate_limited(f"preview#{ip}", PREVIEW_IP_LIMIT_PER_HOUR):
        return _bad("Too many requests. Please slow down.", 429)
    try:
        inp = common.validate_birth_input(common.parse_json_body(event), require_email=False)
        inp = common.resolve_location(inp)
    except ValueError as exc:
        return _bad(str(exc))
    natal = natal_from_birth(inp)
    return common.response(200, blueprint_response(natal, common.now_utc(), plans.level_of(session["email"])))


def sky_handler(_event, _context):
    now = common.now_utc()
    jd = eph.jd_from_datetime(now)
    out = {}
    for p in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"):
        lon, _, spd = eph.position(jd, p)
        n = nakshatra_info(lon)
        out[p] = {"longitude": round(lon, 4), "formatted": fmt_lon(lon), "nakshatra": n["name"], "pada": n["pada"],
                  "retrograde": spd < 0 and p not in ("Rahu", "Ketu")}
    return common.response(200, {"as_of": now.isoformat(), "ayanamsa": "lahiri", "planets": out},
                           extra_headers={"Cache-Control": "public, max-age=300"})

