"""Web push notifications.

The VAPID key pair is created on first use and kept in the alerts table, so no
secret ever has to be typed, pasted or committed. Browsers get the public key
from GET /api/push/key.

Subscriptions: pk=push#<email>, sk=<sha256 of endpoint>.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os

from boto3.dynamodb.conditions import Key

from . import common

_CFG = {"pk": "cfg#vapid", "sk": "vapid"}
_cache: dict = {}
MAX_DEVICES = 10
# The server POSTs to whatever endpoint a browser hands it, so only the browsers' own push services are accepted
# (list from github.com/pushpad/known-push-services): anything else would let a user make our Lambda call any URL.
PUSH_HOSTS = {"fcm.googleapis.com", "android.googleapis.com", "jmt17.google.com", "updates.push.services.mozilla.com"}
PUSH_SUFFIXES = (".notify.windows.com", ".push.apple.com")


def allowed_endpoint(endpoint: str) -> bool:
    from urllib.parse import urlsplit
    try:
        u = urlsplit(endpoint)
        port = u.port
    except ValueError:
        return False
    host = (u.hostname or "").lower()
    return (u.scheme == "https" and not u.username and not u.password and port in (None, 443)
            and (host in PUSH_HOSTS or host.endswith(PUSH_SUFFIXES)))


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def keys() -> dict:
    if _cache:
        return _cache
    t = common.alerts_table()
    item = t.get_item(Key=_CFG).get("Item")
    if not item:
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import ec
        k = ec.generate_private_key(ec.SECP256R1())
        item = {**_CFG,
                "private": _b64(k.private_numbers().private_value.to_bytes(32, "big")),
                "public": _b64(k.public_key().public_bytes(serialization.Encoding.X962,
                                                           serialization.PublicFormat.UncompressedPoint))}
        try:
            t.put_item(Item=item, ConditionExpression="attribute_not_exists(pk)")
        except t.meta.client.exceptions.ConditionalCheckFailedException:
            item = t.get_item(Key=_CFG)["Item"]  # another instance won the race
    _cache.update(private=item["private"], public=item["public"])
    return _cache


def subscribe(email: str, sub: dict) -> None:
    endpoint = str(sub.get("endpoint", ""))
    k = sub.get("keys") or {}
    if len(endpoint) > 1000 or not allowed_endpoint(endpoint) or not k.get("p256dh") or not k.get("auth") \
            or len(str(k["p256dh"])) > 200 or len(str(k["auth"])) > 100:
        raise ValueError("Invalid push subscription")
    sk = hashlib.sha256(endpoint.encode()).hexdigest()
    have = subscriptions(email)
    if len(have) >= MAX_DEVICES and sk not in {h["sk"] for h in have}:
        raise ValueError(f"Notifications are already on for {MAX_DEVICES} devices. Turn one off first.")
    common.alerts_table().put_item(Item={
        "pk": f"push#{email}", "sk": sk,
        "sub": json.dumps({"endpoint": endpoint, "keys": {"p256dh": k["p256dh"], "auth": k["auth"]}}),
        "created_at": common.now_utc().isoformat(),
    })


def unsubscribe(email: str, endpoint: str) -> None:
    common.alerts_table().delete_item(Key={"pk": f"push#{email}", "sk": hashlib.sha256(endpoint.encode()).hexdigest()})


def subscriptions(email: str) -> list[dict]:
    return common.alerts_table().query(KeyConditionExpression=Key("pk").eq(f"push#{email}"))["Items"]


def send(email: str, title: str, body: str, url: str = "/") -> int:
    """Send to every device of this email. Dead subscriptions are removed. Returns how many were delivered."""
    subs = subscriptions(email)
    if not subs:
        return 0
    from py_vapid import Vapid
    from pywebpush import WebPushException, webpush
    vapid = Vapid.from_raw(keys()["private"].encode())
    sender = os.environ.get("SENDER_EMAIL", "alerts@example.com")
    payload = json.dumps({"title": title[:120], "body": body[:240], "url": url})
    ok = 0
    for s in subs:
        try:
            webpush(json.loads(s["sub"]), payload, vapid_private_key=vapid, vapid_claims={"sub": f"mailto:{sender}"},
                    ttl=24 * 3600, timeout=8)
            ok += 1
        except WebPushException as exc:
            status = getattr(exc.response, "status_code", None)
            if status in (404, 410):
                common.alerts_table().delete_item(Key={"pk": s["pk"], "sk": s["sk"]})
            else:
                common.log.warning("push failed for %s: %s", email, exc)
        except Exception:  # noqa: BLE001
            common.log.exception("push error")
    return ok
