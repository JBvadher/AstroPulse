"""Plans, Razorpay payments and push subscriptions.

GET  /api/me/plan                  -> {level, basic, premium_until, prices, key_id, payments_enabled}
POST /api/pay/order {plan}         -> {order_id, amount, currency, key_id}; plan is basic, premium or deep
                                      (deep = one deepest-reasoning chat answer, for Pro members)
POST /api/pay/verify {razorpay_order_id, razorpay_payment_id, razorpay_signature} -> plan
POST /api/pay/webhook              -> Razorpay webhook (order.paid / payment.captured), signature checked
GET  /api/pay/reconcile            -> admin: the last check of our payment records against Razorpay
POST /api/pay/reconcile            -> admin: check now (also runs daily on a schedule with {"reconcile": true})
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
from datetime import datetime, timedelta, timezone

from . import activity, auth, common, plans, push

KEY_ID = os.environ.get("RAZORPAY_KEY_ID", "")
KEY_SECRET = os.environ.get("RAZORPAY_KEY_SECRET", "")
WEBHOOK_SECRET = os.environ.get("RAZORPAY_WEBHOOK_SECRET", "")
RZP = "https://api.razorpay.com/v1"
RECONCILE_DAYS = int(os.environ.get("RECONCILE_DAYS", "35"))  # a little over one Pro month
MAX_ORDER_LOOKUPS = 25  # per run, so one check stays well inside the Lambda time limit
LIST_CAP = 50  # rows kept per list in the stored summary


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


def _rzp_payments(since: datetime, until: datetime) -> list[dict]:
    """Every Razorpay payment created in the window, newest first (the API pages 100 at a time)."""
    out: list[dict] = []
    skip = 0
    while True:
        page = _rzp("GET", f"/payments?from={int(since.timestamp())}&to={int(until.timestamp())}&count=100&skip={skip}")
        items = page.get("items") or []
        out += items
        if len(items) < 100 or skip >= 10000:
            return out
        skip += 100


def _iso(ts) -> str | None:
    try:
        return datetime.fromtimestamp(int(ts), tz=timezone.utc).isoformat()
    except (TypeError, ValueError):
        return None


def reconcile(by: str, days: int = RECONCILE_DAYS) -> dict:
    """Compare Razorpay's payments with the payments we applied, and fix what is safe to fix.

    * captured and applied: fine;
    * captured but not applied (for example a missed webhook): applied now with exactly the webhook's rules (the order
      must be paid in full and carry the buyer's email and plan), so nobody is charged again or gets unpaid access;
    * refunded: recorded on our payment record and shown to the admin; access is not changed automatically;
    * failed, or authorized but never captured: listed (Razorpay returns uncaptured money by itself).
    The summary is stored as the "last check" for the admin panel."""
    now = common.now_utc()
    t = common.alerts_table()
    payments = _rzp_payments(now - timedelta(days=days), now)
    ok = 0
    lookups = 0
    applied_now, not_applied, refunded, failed, uncaptured = [], [], [], [], []
    for p in payments:
        pid, oid, status = str(p.get("id", "")), p.get("order_id"), p.get("status")
        row = {"payment_id": pid, "order_id": oid, "amount": int(p.get("amount") or 0), "status": status,
               "method": p.get("method"), "created_at": _iso(p.get("created_at"))}
        if not pid:
            continue
        rec = t.get_item(Key={"pk": f"payment#{pid}", "sk": "payment"}).get("Item")
        if status == "failed":
            failed.append({**row, "reason": p.get("error_description")})
            continue
        if status == "authorized":
            uncaptured.append(row)
            continue
        refund = int(p.get("amount_refunded") or 0)
        if status == "refunded" or refund > 0:
            if rec and not rec.get("refunded_at"):
                t.update_item(Key={"pk": f"payment#{pid}", "sk": "payment"},
                              UpdateExpression="SET refunded_at = :n, amount_refunded = :a",
                              ExpressionAttributeValues={":n": now.isoformat(), ":a": refund})
                activity.audit("payment_refunded", rec.get("email"), None, None, payment_id=pid, amount_refunded=refund,
                               plan=rec.get("plan"))
            refunded.append({**row, "amount_refunded": refund, "applied": bool(rec), "email": (rec or {}).get("email"),
                             "plan": (rec or {}).get("plan")})
            continue
        if status != "captured":
            continue  # "created": the buyer never finished paying
        if rec:
            ok += 1
            continue
        if not oid or lookups >= MAX_ORDER_LOOKUPS:
            not_applied.append({**row, "why": "no order on this payment" if not oid else "not checked yet: run the check again"})
            continue
        lookups += 1
        order = _rzp("GET", f"/orders/{oid}")
        notes = order.get("notes") or {}
        if _apply_order(order, pid, "reconcile"):
            applied_now.append({**row, "email": str(notes.get("email", "")).lower(), "plan": notes.get("plan")})
        else:
            not_applied.append({**row, "email": str(notes.get("email", "")).lower() or None, "plan": notes.get("plan"),
                                "why": "the order isn't marked paid in full, or has no email and plan"})
    summary = {"at": now.isoformat(), "by": by, "days": days, "checked": len(payments), "ok": ok,
               "applied_now": applied_now[:LIST_CAP], "not_applied": not_applied[:LIST_CAP],
               "refunded": refunded[:LIST_CAP], "failed": failed[:LIST_CAP], "failed_count": len(failed),
               "uncaptured": uncaptured[:LIST_CAP]}
    t.put_item(Item={"pk": "reconcile", "sk": "last", **json.loads(json.dumps(summary), parse_int=int)})
    activity.audit("payments_checked", by if "@" in by else None, None, None, checked=len(payments), ok=ok,
                   applied_now=len(applied_now), not_applied=len(not_applied), refunded=len(refunded), failed=len(failed),
                   uncaptured=len(uncaptured))
    return summary


def last_reconcile() -> dict | None:
    item = common.alerts_table().get_item(Key={"pk": "reconcile", "sk": "last"}).get("Item")
    if not item:
        return None
    item = {k: v for k, v in item.items() if k not in ("pk", "sk")}
    return json.loads(json.dumps(item, default=common.json_default))


def handler(event, _context):
    if event.get("reconcile") is True:  # the daily schedule
        if not (KEY_ID and KEY_SECRET):
            return {"skipped": "payments are not configured"}
        s = reconcile("schedule")
        return {k: (len(v) if isinstance(v, list) else v) for k, v in s.items()}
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

        if path == "/api/pay/reconcile":
            if not auth.is_admin(email):
                return common.response(403, {"error": "Admins only."})
            if method == "GET":
                return common.response(200, {"last": last_reconcile(), "configured": bool(KEY_ID and KEY_SECRET),
                                             "days": RECONCILE_DAYS})
            if not (KEY_ID and KEY_SECRET):
                return common.response(503, {"error": "Payments are not switched on, so there is nothing to check."})
            if common.rate_limited(f"reconcile#{email}", 12):
                return common.response(429, {"error": "Checked many times this hour. Please wait a little."})
            return common.response(200, {"last": json.loads(json.dumps(reconcile(email), default=common.json_default)),
                                         "configured": True, "days": RECONCILE_DAYS})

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
