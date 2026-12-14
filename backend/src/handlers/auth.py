"""Passwordless login with a 6-digit email code, and session tokens.

POST /api/auth/start   {email}          -> emails a code (valid 10 min, 5 attempts)
POST /api/auth/verify  {email, code}    -> {token, email, is_admin}
POST /api/auth/logout                   -> revokes the session
Sessions live 30 days (sliding) and are stored hashed.

Payment gateways review the checkout flow with a test login (Razorpay asks for a username and password), so one
optional reviewer account (REVIEWER_EMAIL) signs in with a fixed password (REVIEWER_PASSWORD, at least 12
characters, a NoEcho deploy parameter) instead of an emailed code. It never has admin rights, never gets an
emailed code and can't change its email.
"""
from __future__ import annotations

import hashlib
import hmac
import html
import os
import secrets
import time

from . import activity, common

SESSION_DAYS = int(os.environ.get("SESSION_DAYS", "30"))
OTP_TTL = 600
OTP_MAX_ATTEMPTS = 5
# Each new code allows 5 tries, so without a daily cap someone could keep requesting codes and guessing; 20 wrong
# codes a day per address keeps the odds of guessing a 6-digit code negligible.
VERIFY_FAILS_PER_DAY = 20
VERIFY_PER_IP_PER_HOUR = 30
REVIEWER_MIN_LEN = 12


def admin_emails() -> set[str]:
    return {e.strip().lower() for e in os.environ.get("ADMIN_EMAILS", "").split(",") if e.strip()}


def is_reviewer(email: str) -> bool:
    r = os.environ.get("REVIEWER_EMAIL", "").strip().lower()
    return bool(r) and email.strip().lower() == r


def is_admin(email: str) -> bool:
    return email.lower() in admin_emails() and not is_reviewer(email)


def _reviewer_password() -> str:
    pw = os.environ.get("REVIEWER_PASSWORD", "")
    return pw if len(pw) >= REVIEWER_MIN_LEN else ""


def _reviewer_login(email: str, data: dict, ip: str):
    """Password check for the reviewer account; returns an error response, or None when it passes."""
    if common.rate_limited(f"review-ip#{ip}", 20) or common.rate_limited(f"review#{email}", 60):
        activity.audit("rate_limited", email, ip=ip, route="auth/verify")
        return common.response(429, {"error": "Too many attempts. Please wait a while."})
    expected = _reviewer_password()
    given = str(data.get("password") or data.get("code") or "")
    if not expected or not hmac.compare_digest(given.encode(), expected.encode()):
        activity.audit("login_failed", email, ip=ip, method="password")
        return common.response(400, {"error": "That password is wrong."})
    return None


def _h(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


# --- one-time codes -------------------------------------------------------------

def issue_code(email: str, purpose: str, ip: str, extra: dict | None = None) -> None:
    code = f"{secrets.randbelow(1_000_000):06d}"
    common.alerts_table().put_item(Item={
        "pk": f"otp#{email}", "sk": purpose, "code_hash": _h(f"{email}|{purpose}|{code}"),
        "attempts": 0, "ttl": int(time.time()) + OTP_TTL, **(extra or {}),
    })
    from engine.email_templates import code_email
    title, page = code_email(code, purpose)
    text = f"{title}\n\nYour code is {code}\nIt expires in 10 minutes. If you didn't request it, ignore this email."
    activity.send_and_log(f"code_{purpose.split('#')[0]}", email, f"{code} is your Astro Pulse code", page, text,
                          store_html=False)


def check_code(email: str, purpose: str, code: str) -> dict | None:
    t = common.alerts_table()
    item = t.get_item(Key={"pk": f"otp#{email}", "sk": purpose}).get("Item")
    if not item or int(item.get("ttl", 0)) < time.time():
        return None
    if int(item.get("attempts", 0)) >= OTP_MAX_ATTEMPTS:
        return None
    if not hmac.compare_digest(item["code_hash"], _h(f"{email}|{purpose}|{code.strip()}")):
        t.update_item(Key={"pk": f"otp#{email}", "sk": purpose}, UpdateExpression="ADD attempts :one",
                      ExpressionAttributeValues={":one": 1})
        return None
    t.delete_item(Key={"pk": f"otp#{email}", "sk": purpose})
    return item


def _fail_key(email: str) -> dict:
    return {"pk": f"rl#codefail#{email}", "sk": common.now_utc().strftime("%Y-%m-%d")}


def too_many_failures(email: str) -> bool:
    item = common.alerts_table().get_item(Key=_fail_key(email)).get("Item") or {}
    return int(item.get("hits", 0)) >= VERIFY_FAILS_PER_DAY


def record_failure(email: str) -> None:
    common.alerts_table().update_item(Key=_fail_key(email), UpdateExpression="ADD hits :one SET #t = :ttl",
                                      ExpressionAttributeNames={"#t": "ttl"},
                                      ExpressionAttributeValues={":one": 1, ":ttl": int(time.time()) + 2 * 86400})


# --- sessions ----------------------------------------------------------------------

def create_session(email: str, ip: str) -> str:
    token = secrets.token_urlsafe(32)
    now = common.now_utc().isoformat()
    common.alerts_table().put_item(Item={
        "pk": f"session#{_h(token)}", "sk": "session", "email": email, "created_at": now, "last_seen": now,
        "ip": ip, "ttl": int(time.time()) + SESSION_DAYS * 86400,
    })
    return token


def _bearer(event: dict) -> str | None:
    h = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    auth = h.get("authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return None


def session_from_event(event: dict) -> dict | None:
    token = _bearer(event)
    if not token or len(token) > 100:
        return None
    t = common.alerts_table()
    key = {"pk": f"session#{_h(token)}", "sk": "session"}
    item = t.get_item(Key=key).get("Item")
    if not item or int(item.get("ttl", 0)) < time.time():
        return None
    # sliding expiry, at most once an hour
    if time.time() - common.datetime.fromisoformat(item["last_seen"]).timestamp() > 3600:
        t.update_item(Key=key, UpdateExpression="SET last_seen = :n, #t = :ttl", ExpressionAttributeNames={"#t": "ttl"},
                      ExpressionAttributeValues={":n": common.now_utc().isoformat(),
                                                 ":ttl": int(time.time()) + SESSION_DAYS * 86400})
    item["_key"] = key
    return item


def require_session(event: dict):
    s = session_from_event(event)
    if not s:
        return None, common.response(401, {"error": "Please log in again."})
    return s, None


def activate_pending(email: str) -> int:
    """Entering a login code proves the address, which is exactly what the confirmation link checks."""
    from boto3.dynamodb.conditions import Key
    from . import plans
    users = common.users_table()
    status = "active" if plans.at_least(email, "basic") else "paused"
    n = 0
    for c in users.query(IndexName="EmailIndex", KeyConditionExpression=Key("email").eq(email))["Items"]:
        if c.get("status") == "pending":
            users.update_item(Key={"user_id": c["user_id"]}, UpdateExpression="SET #s = :s, confirmed_at = :t",
                              ExpressionAttributeNames={"#s": "status"},
                              ExpressionAttributeValues={":s": status, ":t": common.now_utc().isoformat()})
            n += 1
    return n


# --- handlers ----------------------------------------------------------------------

def handler(event, _context):
    path = event.get("rawPath", "")
    ip = common.client_ip(event)
    if path.endswith("/logout"):
        s = session_from_event(event)
        if s:
            common.alerts_table().delete_item(Key=s["_key"])
            activity.audit("logout", s["email"], ip=ip)
        return common.response(200, {"ok": True})
    try:
        data = common.parse_json_body(event)
    except ValueError as exc:
        return common.response(400, {"error": str(exc)})
    email = str(data.get("email", "")).strip().lower()
    if not common.EMAIL_RE.match(email):
        return common.response(400, {"error": "Enter a valid email address."})

    if path.endswith("/start"):
        if is_reviewer(email):
            if not _reviewer_password():
                return common.response(403, {"error": "This test account is switched off."})
            return common.response(200, {"ok": True, "password": True,
                                         "message": "This is the test account. Enter its password."})
        if common.rate_limited(f"otp-ip#{ip}", 20) or common.rate_limited(f"otp#{email}", 5):
            activity.audit("rate_limited", email, ip=ip, route="auth/start")
            return common.response(429, {"error": "Too many codes requested. Please wait a while."})
        try:
            issue_code(email, "login", ip)
        except Exception:  # noqa: BLE001
            common.log.exception("login code email failed")
            return common.response(502, {"error": "We couldn't send the code to this address. Please check it and try again."})
        activity.audit("login_code_sent", email, ip=ip)
        return common.response(200, {"ok": True, "message": f"We emailed a 6-digit code to {html.escape(email)}."})

    if path.endswith("/verify"):
        if is_reviewer(email):
            err = _reviewer_login(email, data, ip)
            if err:
                return err
        else:
            if common.rate_limited(f"verify-ip#{ip}", VERIFY_PER_IP_PER_HOUR) or too_many_failures(email):
                activity.audit("rate_limited", email, ip=ip, route="auth/verify")
                return common.response(429, {"error": "Too many wrong codes. Please try again later."})
            if not check_code(email, "login", str(data.get("code", ""))):
                record_failure(email)
                activity.audit("login_failed", email, ip=ip)
                return common.response(400, {"error": "That code is wrong or expired."})
        token = create_session(email, ip)
        try:
            activated = activate_pending(email)
        except Exception:  # noqa: BLE001 - never block a login on this
            common.log.exception("activate_pending failed")
            activated = 0
        activity.audit("login", email, ip=ip, activated_charts=activated or None,
                       method="reviewer" if is_reviewer(email) else None)
        common.touch_person(email, "login")  # so the admin panel lists them before they save a chart
        return common.response(200, {"token": token, "email": email, "is_admin": is_admin(email)})

    return common.response(404, {"error": "Not found"})
