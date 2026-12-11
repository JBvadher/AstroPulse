"""Paid plans.

basic   (₹51, one-time): every transit report, alert emails and push on/off, full Career and Love.
premium (₹151, 30 days): everything in basic plus the Ask Astro Pulse chat.

One record per email in the alerts table: pk=plan#<email>, sk=plan.
Admins always have premium.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from . import auth, common

PRICES = {"basic": 5100, "premium": 15100}  # paise
PREMIUM_DAYS = 30
LEVELS = {"free": 0, "basic": 1, "premium": 2}


def _key(email: str) -> dict:
    return {"pk": f"plan#{email.lower()}", "sk": "plan"}


def get_plan(email: str | None) -> dict:
    """{'level': free|basic|premium, 'basic': bool, 'premium_until': iso|None}"""
    if not email:
        return {"level": "free", "basic": False, "premium_until": None}
    if auth.is_admin(email):
        return {"level": "premium", "basic": True, "premium_until": None, "admin": True}
    item = common.alerts_table().get_item(Key=_key(email)).get("Item") or {}
    until = item.get("premium_until")
    premium = bool(until and datetime.fromisoformat(until) > common.now_utc())
    basic = bool(item.get("basic")) or premium
    return {"level": "premium" if premium else "basic" if basic else "free", "basic": basic, "premium_until": until}


def level_of(email: str | None) -> str:
    return get_plan(email)["level"]


def at_least(email: str | None, level: str) -> bool:
    return LEVELS[level_of(email)] >= LEVELS[level]


def grant(email: str, plan: str, payment_id: str, amount: int, via: str) -> dict:
    """Idempotent per payment id: a payment that was already applied is not applied twice."""
    t = common.alerts_table()
    try:
        t.put_item(Item={"pk": f"payment#{payment_id}", "sk": "payment", "email": email, "plan": plan,
                         "amount": amount, "via": via, "at": common.now_utc().isoformat()},
                   ConditionExpression="attribute_not_exists(pk)")
    except t.meta.client.exceptions.ConditionalCheckFailedException:
        return get_plan(email)
    if plan == "basic":
        t.update_item(Key=_key(email), UpdateExpression="SET basic = :t, basic_at = :n",
                      ExpressionAttributeValues={":t": True, ":n": common.now_utc().isoformat()})
    else:
        cur = (t.get_item(Key=_key(email)).get("Item") or {}).get("premium_until")
        start = max(common.now_utc(), datetime.fromisoformat(cur)) if cur else common.now_utc()
        until = (start + timedelta(days=PREMIUM_DAYS)).astimezone(timezone.utc).isoformat()
        t.update_item(Key=_key(email), UpdateExpression="SET premium_until = :u, basic = :t",
                      ExpressionAttributeValues={":u": until, ":t": True})
    from . import activity
    activity.audit("payment", email, None, None, plan=plan, amount=amount, payment_id=payment_id, via=via)
    return get_plan(email)
