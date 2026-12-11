"""Activity logging for the admin panel: every email, audit event and worker run.

LogsTable layout (pk / sk, all items expire via `ttl`):
  email#YYYY-MM-DD      / <iso>#<id>   one row per email sent (or failed)
  uemail#<user_id>      / <iso>#<id>   per-chart email history (pointer copy)
  msg#<ses message id>  / msg          pointer used by SES delivery feedback
  audit#YYYY-MM-DD      / <iso>#<id>   signups, logins, confirmations, changes, errors
  run                   / <iso>        transit-worker run summaries
"""
from __future__ import annotations

import base64
import gzip
import os
import secrets
import time
from datetime import timedelta

from engine.mailer import send_email

from . import common

LOGS_TABLE = os.environ.get("LOGS_TABLE", "AstroPulseLogs")
RETENTION_DAYS = int(os.environ.get("LOG_RETENTION_DAYS", "400"))
STORE_HTML = os.environ.get("LOG_EMAIL_HTML", "true").lower() == "true"


def logs_table():
    return common.dynamodb().Table(LOGS_TABLE)


def _ttl() -> int:
    return int(time.time()) + RETENTION_DAYS * 86400


def _clean(d: dict) -> dict:
    """DynamoDB rejects floats and empty strings in some places; keep it simple."""
    out = {}
    for k, v in d.items():
        if v is None or v == "":
            continue
        if isinstance(v, float):
            v = str(round(v, 6))
        out[k] = v
    return out


def audit(kind: str, email: str | None = None, user_id: str | None = None, ip: str | None = None, **details) -> None:
    now = common.now_utc()
    try:
        logs_table().put_item(Item=_clean({
            "pk": f"audit#{now.date().isoformat()}",
            "sk": f"{now.isoformat()}#{secrets.token_hex(3)}",
            "kind": kind, "email": email, "user_id": user_id, "ip": ip,
            "details": {k: str(v) for k, v in details.items() if v is not None} or None,
            "ttl": _ttl(),
        }))
    except Exception:  # noqa: BLE001 - logging must never break the request
        common.log.exception("audit log failed")


def send_and_log(kind: str, to: str, subject: str, html_body: str, text_body: str,
                 unsubscribe_url: str | None = None, user_id: str | None = None,
                 events: list | None = None, writer: str | None = None, store_html: bool = True) -> str | None:
    """Send through SES and record the result. Re-raises send failures after logging them."""
    now = common.now_utc()
    log_id = secrets.token_hex(4)
    sk = f"{now.isoformat()}#{log_id}"
    item = {
        "pk": f"email#{now.date().isoformat()}", "sk": sk, "kind": kind, "to": to, "subject": subject,
        "user_id": user_id, "writer": writer, "ttl": _ttl(),
        "events": [{"title": e.title, "type": e.type, "severity": e.severity, "exact_utc": e.exact_utc} for e in (events or [])] or None,
    }
    if store_html and STORE_HTML:
        packed = base64.b64encode(gzip.compress(html_body.encode())).decode()
        if len(packed) < 300_000:
            item["html_gz"] = packed
    error = None
    msg_id = None
    try:
        msg_id = send_email(to, subject, html_body, text_body, unsubscribe_url)
        item["status"] = "sent" if msg_id else "dry_run"
        item["message_id"] = msg_id
    except Exception as exc:  # noqa: BLE001
        error = exc
        item["status"] = "failed"
        item["error"] = str(exc)[:500]
    try:
        t = logs_table()
        t.put_item(Item=_clean(item))
        if user_id:
            t.put_item(Item=_clean({"pk": f"uemail#{user_id}", "sk": sk, "kind": kind, "subject": subject,
                                    "status": item["status"], "log_pk": item["pk"], "ttl": _ttl()}))
        if msg_id:
            t.put_item(Item={"pk": f"msg#{msg_id}", "sk": "msg", "log_pk": item["pk"], "log_sk": sk,
                             "user_id": user_id or "-", "ttl": _ttl()})
    except Exception:  # noqa: BLE001
        common.log.exception("email log failed")
    if error:
        raise error
    return msg_id


def log_run(stats: dict, started_iso: str, duration_s: float, errors: list[str]) -> None:
    try:
        logs_table().put_item(Item=_clean({
            "pk": "run", "sk": started_iso, "duration_s": str(round(duration_s, 2)),
            **{k: (int(v) if isinstance(v, (int, float)) else str(v)) for k, v in stats.items()}, "error_details": errors[:20] or None, "ttl": _ttl(),
        }))
    except Exception:  # noqa: BLE001
        common.log.exception("run log failed")


def date_keys(days: int, prefix: str) -> list[str]:
    today = common.now_utc().date()
    return [f"{prefix}#{(today - timedelta(days=i)).isoformat()}" for i in range(days)]
