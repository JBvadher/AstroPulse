"""Plans, Razorpay payments and push subscriptions.

GET  /api/me/plan                  -> {level, basic, premium_until, prices, key_id, payments_enabled}
POST /api/pay/order {plan}         -> {order_id, amount, currency, key_id}; plan is basic, premium or deep
                                      (deep = one deepest-reasoning chat answer, for Pro members)
POST /api/pay/verify {razorpay_order_id, razorpay_payment_id, razorpay_signature} -> plan
POST /api/pay/webhook              -> Razorpay webhook (order.paid / payment.captured), signature checked
GET  /api/push/key                 -> {public_key}
POST /api/push/subscribe {subscription}
POST /api/push/unsubscribe {endpoint}
POST /api/push/test                -> sends a test notification to your devices

The key secret and webhook secret come from deploy parameters (NoEcho) and never leave the server.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import urllib.error
import urllib.request

from . import auth, common, plans, push

KEY_ID = os.environ.get("RAZORPAY_KEY_ID", "")
KEY_SECRET = os.environ.get("RAZORPAY_KEY_SECRET", "")
WEBHOOK_SECRET = os.environ.get("RAZORPAY_WEBHOOK_SECRET", "")
RZP = "https://api.razorpay.com/v1"


def _rzp(method: str, path: str, body: dict | None = None) -> dict:
    req = urllib.request.Request(RZP + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json",
                                          "Authorization": "Basic " + base64.b64encode(f"{KEY_ID}:{KEY_SECRET}".encode()).decode()})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:  # noqa: S310 - fixed https host
            return json.loads(r.read())
    except urllib.error.HTTPError as exc:
        common.log.error("razorpay %s %s -> %s %s", method, path, exc.code, exc.read()[:300])
        raise


def _plan_view(email: str) -> dict:
    return {**plans.get_plan(email), "prices": plans.PRODUCTS, "key_id": KEY_ID, "payments_enabled": bool(KEY_ID and KEY_SECRET),
            "premium_days": plans.PREMIUM_DAYS}


def _apply_order(order: dict, payment_id: str, via: str) -> dict | None:
    notes = order.get("notes") or {}
    email, plan = str(notes.get("email", "")).lower(), notes.get("plan")
    if order.get("status") != "paid" or plan not in plans.PRODUCTS or not email:
        return None
    if int(order.get("amount_paid", 0)) < plans.PRODUCTS[plan]:
        return None
    return plans.grant(email, plan, payment_id, int(order["amount_paid"]), via)


def handler(event, _context):
    method = event.get("requestContext", {}).get("http", {}).get("method", "GET").upper()
    path = event.get("rawPath", "").rstrip("/")
    try:
        if path == "/api/pay/webhook" and method == "POST":
            return _webhook(event)
        if path == "/api/push/key":
            return common.response(200, {"public_key": push.keys()["public"]})

        session, err = auth.require_session(event)
        if err:
            return err
        email = session["email"]
        data = common.parse_json_body(event) if method == "POST" else {}

        if path == "/api/me/plan":
            return common.response(200, _plan_view(email))

        if path == "/api/pay/order" and method == "POST":
            plan = data.get("plan")
            if plan not in plans.PRODUCTS:
                return common.response(400, {"error": "Choose a plan."})
            if not (KEY_ID and KEY_SECRET):
                return common.response(503, {"error": "Payments are not switched on yet. Please try again soon."})
            if plan == "basic" and plans.at_least(email, "basic"):
                return common.response(409, {"error": "You already have this plan."})
            if plan == "deep" and not plans.at_least(email, "premium"):
                return common.response(402, {"error": "Deep answers are part of Ask Astro Pulse in Pro.", "plan_required": "premium"})
            if plan == "deep" and auth.is_admin(email):
                return common.response(409, {"error": "Deep answers are free for admins."})
            if common.rate_limited(f"order#{email}", 20):
                return common.response(429, {"error": "Too many attempts. Please wait a while."})
            order = _rzp("POST", "/orders", {"amount": plans.PRODUCTS[plan], "currency": "INR",
                                             "receipt": f"ap-{plan}-{common.new_token()[:12]}",
                                             "notes": {"email": email, "plan": plan}})
            return common.response(200, {"order_id": order["id"], "amount": order["amount"], "currency": "INR",
                                         "key_id": KEY_ID, "plan": plan, "email": email})

        if path == "/api/pay/verify" and method == "POST":
            oid, pid, sig = (str(data.get(k, "")) for k in ("razorpay_order_id", "razorpay_payment_id", "razorpay_signature"))
            want = hmac.new(KEY_SECRET.encode(), f"{oid}|{pid}".encode(), hashlib.sha256).hexdigest()
            if not (oid and pid and KEY_SECRET and hmac.compare_digest(want, sig)):
                return common.response(400, {"error": "We couldn't verify that payment. If money was taken, it will be applied automatically within a few minutes."})
            order = _rzp("GET", f"/orders/{oid}")
            if str((order.get("notes") or {}).get("email", "")).lower() != email:
                return common.response(403, {"error": "This payment belongs to another account."})
            if not _apply_order(order, pid, "checkout"):
                return common.response(202, {"pending": True, "message": "Payment received. It will be applied in a minute.", **_plan_view(email)})
            return common.response(200, {"ok": True, **_plan_view(email)})

        if path == "/api/push/subscribe" and method == "POST":
            push.subscribe(email, data.get("subscription") or {})
            return common.response(200, {"ok": True})
        if path == "/api/push/unsubscribe" and method == "POST":
            push.unsubscribe(email, str(data.get("endpoint", "")))
            return common.response(200, {"ok": True})
        if path == "/api/push/test" and method == "POST":
            if common.rate_limited(f"pushtest#{email}", 5):
                return common.response(429, {"error": "Too many tests."})
            n = push.send(email, "Astro Pulse is connected ✨", "You'll get a nudge here before every transit that matters to you.", "./#/account")
            return common.response(200, {"sent": n})
    except ValueError as exc:
        return common.response(400, {"error": str(exc)})
    except urllib.error.URLError:
        return common.response(502, {"error": "The payment service didn't respond. Please try again."})
    return common.response(404, {"error": "Not found"})


def _webhook(event):
    body = event.get("body") or ""
    if event.get("isBase64Encoded"):
        body = base64.b64decode(body).decode()
    sig = {k.lower(): v for k, v in (event.get("headers") or {}).items()}.get("x-razorpay-signature", "")
    want = hmac.new(WEBHOOK_SECRET.encode(), body.encode(), hashlib.sha256).hexdigest()
    if not WEBHOOK_SECRET or not hmac.compare_digest(want, sig):
        return common.response(401, {"error": "bad signature"})
    data = json.loads(body)
    payload = data.get("payload") or {}
    pay = (payload.get("payment") or {}).get("entity") or {}
    order = (payload.get("order") or {}).get("entity")
    oid = (order or {}).get("id") or pay.get("order_id")
    if data.get("event") in ("order.paid", "payment.captured") and oid and pay.get("id"):
        if not order or order.get("status") != "paid":
            order = _rzp("GET", f"/orders/{oid}")
        _apply_order(order, pay["id"], "webhook")
    return common.response(200, {"ok": True})
