"""Shared helpers for the Lambda handlers: DynamoDB access, validation,
rate limiting, geocoding and HTTP responses."""
from __future__ import annotations

import json
import logging
import os
import re
import secrets
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from functools import lru_cache

log = logging.getLogger()
log.setLevel(os.environ.get("LOG_LEVEL", "INFO"))

USERS_TABLE = os.environ.get("USERS_TABLE", "AstroPulseUsers")
ALERTS_TABLE = os.environ.get("ALERTS_TABLE", "AstroPulseAlerts")
API_BASE_URL = os.environ.get("API_BASE_URL", "").rstrip("/")
ALLOWED_ORIGIN = os.environ.get("ALLOWED_ORIGIN", "*")

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+'-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TIME_RE = re.compile(r"^\d{2}:\d{2}(:\d{2})?$")


@lru_cache(maxsize=1)
def dynamodb():
    import boto3
    return boto3.resource("dynamodb")


def users_table():
    return dynamodb().Table(USERS_TABLE)


def alerts_table():
    return dynamodb().Table(ALERTS_TABLE)


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def new_token() -> str:
    return secrets.token_urlsafe(24)


# --- HTTP ---------------------------------------------------------------------------

def json_default(o):
    """DynamoDB returns Decimals: send whole numbers as int, others as float."""
    from decimal import Decimal
    if isinstance(o, Decimal):
        return int(o) if o == o.to_integral_value() else float(o)
    if isinstance(o, (set, frozenset)):
        return sorted(o)
    return str(o)


# HTML pages served by the API (unsubscribe, confirm) carry tokens in their URL: no framing, no referrer, no scripts.
HTML_SECURITY_HEADERS = {
    "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; "
                               "frame-ancestors 'none'; base-uri 'none'",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
}


def response(status: int, body, content_type: str = "application/json", extra_headers: dict | None = None) -> dict:
    headers = {"Content-Type": content_type, "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}
    if content_type.startswith("text/html"):
        headers.update(HTML_SECURITY_HEADERS)
    if extra_headers:
        headers.update(extra_headers)
    return {
        "statusCode": status,
        "headers": headers,
        "body": body if isinstance(body, str) else json.dumps(body, default=json_default),
    }


def parse_json_body(event: dict) -> dict:
    body = event.get("body") or "{}"
    if event.get("isBase64Encoded"):
        import base64
        body = base64.b64decode(body).decode()
    try:
        data = json.loads(body)
    except json.JSONDecodeError as exc:
        raise ValueError("Body must be valid JSON") from exc
    if not isinstance(data, dict):
        raise ValueError("Body must be a JSON object")
    return data


def client_ip(event: dict) -> str:
    return (event.get("requestContext", {}).get("http", {}).get("sourceIp")
            or event.get("headers", {}).get("x-forwarded-for", "unknown").split(",")[0].strip())


def query_params(event: dict) -> dict:
    return event.get("queryStringParameters") or {}


def form_params(event: dict) -> dict:
    """Merge querystring and urlencoded body (for one-click POST unsubscribe)."""
    params = dict(query_params(event))
    body = event.get("body") or ""
    if event.get("isBase64Encoded") and body:
        import base64
        body = base64.b64decode(body).decode()
    if body and "=" in body and not body.lstrip().startswith("{"):
        params.update({k: v[0] for k, v in urllib.parse.parse_qs(body).items()})
    return params


def html_page(title: str, message: str, status: int = 200) -> dict:
    page = (f"<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width'>"
            f"<title>{title}</title><style>body{{font-family:Georgia,serif;background:#f5f3ee;color:#1d1b16;"
            f"display:flex;justify-content:center;padding:48px}} .c{{max-width:520px;background:#fff;padding:32px;"
            f"border-radius:12px}} h1{{color:#3b2a6b}} button{{background:#3b2a6b;color:#fff;border:0;padding:10px 18px;"
            f"border-radius:8px;font-size:15px;cursor:pointer}}</style></head><body><div class='c'><h1>{title}</h1>"
            f"{message}</div></body></html>")
    return response(status, page, "text/html; charset=utf-8")


# --- validation ---------------------------------------------------------------------

AYANAMSA_ALIASES = {"lahiri": "lahiri", "chitrapaksha": "lahiri", "lahiri / chitrapaksha": "lahiri",
                    "raman": "raman", "kp": "krishnamurti", "krishnamurti": "krishnamurti",
                    "true_chitrapaksha": "true_chitrapaksha", "yukteshwar": "yukteshwar"}


def validate_birth_input(data: dict, require_email: bool) -> dict:
    errors = []
    out = {}
    if require_email:
        email = str(data.get("email", "")).strip().lower()
        if not EMAIL_RE.match(email) or len(email) > 254:
            errors.append("A valid email address is required")
        out["email"] = email
    name = str(data.get("name", "")).strip()[:80]
    out["name"] = name or None
    date = str(data.get("date", "")).strip()
    if not DATE_RE.match(date):
        errors.append("date must be YYYY-MM-DD")
    else:
        y = int(date[:4])
        if not 1800 <= y <= 2399:
            errors.append("date must be between 1800 and 2399 (ephemeris range)")
        try:
            datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            errors.append("date is not a real calendar date")
    out["date"] = date
    t = str(data.get("time", "")).strip()
    if not TIME_RE.match(t):
        errors.append("time must be HH:MM or HH:MM:SS (24h)")
    else:
        hh, mm, *ss = (int(x) for x in t.split(":"))
        if hh > 23 or mm > 59 or (ss and ss[0] > 59):
            errors.append("time is out of range")
    out["time"] = t if len(t) == 8 else (t + ":00" if t else t)
    out["place"] = (str(data.get("place", "")).strip()[:200]) or None
    lat, lon = data.get("latitude"), data.get("longitude")
    if lat is not None and lon is not None:
        try:
            lat, lon = float(lat), float(lon)
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                raise ValueError
        except (TypeError, ValueError):
            errors.append("latitude/longitude out of range")
    elif not out["place"]:
        errors.append("place or latitude/longitude is required")
    out["latitude"], out["longitude"] = lat, lon
    out["timezone"] = (str(data.get("timezone")).strip() if data.get("timezone") else None)
    ay = str(data.get("ayanamsa", "lahiri")).strip().lower()
    if ay not in AYANAMSA_ALIASES:
        errors.append(f"ayanamsa must be one of {sorted(set(AYANAMSA_ALIASES.values()))}")
    out["ayanamsa"] = AYANAMSA_ALIASES.get(ay, "lahiri")
    if errors:
        raise ValueError("; ".join(errors))
    return out


# --- geocoding / timezone ---------------------------------------------------------

def geocode(place: str) -> tuple[float, float, str]:
    """Server-side fallback geocoding via OpenStreetMap Nominatim (1 request,
    identified User-Agent, per the usage policy). The frontend normally sends
    coordinates already."""
    q = urllib.parse.urlencode({"q": place, "format": "json", "limit": 1})
    req = urllib.request.Request(f"https://nominatim.openstreetmap.org/search?{q}",
                                 headers={"User-Agent": "AstroPulse/1.0 (transit alerts)"})
    with urllib.request.urlopen(req, timeout=8) as r:  # noqa: S310 - fixed https host
        results = json.loads(r.read())
    if not results:
        raise ValueError(f"Could not find the place '{place}'. Try 'City, Country'.")
    return float(results[0]["lat"]), float(results[0]["lon"]), results[0].get("display_name", place)


@lru_cache(maxsize=1)
def _tzfinder():
    from timezonefinder import TimezoneFinder
    return TimezoneFinder()


def timezone_for(lat: float, lon: float) -> str:
    tz = _tzfinder().timezone_at(lat=lat, lng=lon)
    if not tz:
        raise ValueError("Could not determine the time zone for these coordinates")
    return tz


def resolve_location(inp: dict) -> dict:
    if inp["latitude"] is None:
        lat, lon, display = geocode(inp["place"])
        inp["latitude"], inp["longitude"] = lat, lon
        inp["place"] = display
    if not inp["timezone"]:
        inp["timezone"] = timezone_for(inp["latitude"], inp["longitude"])
    else:
        from zoneinfo import ZoneInfo
        try:
            ZoneInfo(inp["timezone"])
        except Exception as exc:  # noqa: BLE001
            raise ValueError("timezone must be an IANA name such as Asia/Kolkata") from exc
    return inp


# --- rate limiting -------------------------------------------------------------------

def rate_limited(bucket: str, limit: int, window_seconds: int = 3600) -> bool:
    """Fixed-window counter in DynamoDB. Returns True if the caller is over the limit."""
    window = int(time.time() // window_seconds)
    try:
        resp = alerts_table().update_item(
            Key={"pk": f"rl#{bucket}", "sk": str(window)},
            UpdateExpression="ADD hits :one SET #ttl = :ttl",
            ExpressionAttributeNames={"#ttl": "ttl"},
            ExpressionAttributeValues={":one": 1, ":ttl": int(time.time()) + 2 * window_seconds},
            ReturnValues="UPDATED_NEW",
        )
        return int(resp["Attributes"]["hits"]) > limit
    except Exception:  # noqa: BLE001 - fail open on limiter errors, but log
        log.exception("rate limiter error")
        return False


# --- people index ---------------------------------------------------------------------

PEOPLE_PK = "people"


def touch_person(email: str | None, why: str) -> None:
    """One row per account (pk=people, sk=email) so the admin panel lists everyone who logged in, paid, saved a chart
    or was given free access, including people who never saved a chart. `why` is login, payment, chart or comp.
    Never raises: bookkeeping must not break a login or a payment."""
    if not email:
        return
    now = now_utc().isoformat()
    expr = "SET first_seen = if_not_exists(first_seen, :n), last_seen = :n, #w = :n"
    vals: dict = {":n": now}
    if why == "login":
        expr += " ADD logins :one"
        vals[":one"] = 1
    try:
        alerts_table().update_item(Key={"pk": PEOPLE_PK, "sk": email.strip().lower()}, UpdateExpression=expr,
                                   ExpressionAttributeNames={"#w": f"last_{why}"}, ExpressionAttributeValues=vals)
    except Exception:  # noqa: BLE001
        log.exception("people index update failed")


def api_base(event: dict | None = None) -> str:
    """Public base URL of the API: from the request when available (avoids a
    circular reference in the SAM template), else from API_BASE_URL."""
    if event:
        domain = event.get("requestContext", {}).get("domainName")
        if domain:
            return f"https://{domain}"
    return API_BASE_URL


def unsubscribe_url(base: str, user_id: str, token: str) -> str:
    return f"{base}/api/unsubscribe?u={urllib.parse.quote(user_id)}&t={urllib.parse.quote(token)}"


def confirm_url(base: str, user_id: str, token: str) -> str:
    return f"{base}/api/confirm?u={urllib.parse.quote(user_id)}&t={urllib.parse.quote(token)}"
