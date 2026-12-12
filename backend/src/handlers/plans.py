"""Paid plans.

basic   (₹51, one-time): every transit report, alert emails and push on/off, full Career and Love.
premium (₹151, 30 days): everything in basic plus the Ask Astro Pulse chat (standard answers, monthly allowance).
deep    (₹99 each): one "deepest reasoning" chat answer from the most capable model, bought per answer by Pro
        members and kept as a credit (deep_credits on the plan record) until used. Admins never pay for these.

One record per email in the alerts table: pk=plan#<email>, sk=plan.
Admins always have premium. Admins can also give anyone free full access ("comp"), e.g. friends and
family; those emails are listed under pk=comp#list so the admin panel can show them.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from . import auth, common

PRICES = {"basic": 5100, "premium": 15100}  # paise
DEEP_PRICE = 9900  # one deepest-reasoning chat answer, paise
PRODUCTS = {**PRICES, "deep": DEEP_PRICE}  # everything that can be ordered
PREMIUM_DAYS = 30
LEVELS = {"free": 0, "basic": 1, "premium": 2}


def _key(email: str) -> dict:
    return {"pk": f"plan#{email.lower()}", "sk": "plan"}


def get_plan(email: str | None) -> dict:
    """{'level': free|basic|premium, 'basic': bool, 'premium_until': iso|None}"""
    if not email:
        return {"level": "free", "basic": False, "premium_until": None}
    if auth.is_admin(email):
        return {"level": "premium", "basic": True, "premium_until": None, "admin": True, "deep_credits": 0}
    item = common.alerts_table().get_item(Key=_key(email)).get("Item") or {}
    credits = int(item.get("deep_credits", 0) or 0)
    if item.get("comp"):
        return {"level": "premium", "basic": True, "premium_until": None, "comp": True, "deep_credits": credits}
    until = item.get("premium_until")
    premium = bool(until and datetime.fromisoformat(until) > common.now_utc())
    basic = bool(item.get("basic")) or premium
    return {"level": "premium" if premium else "basic" if basic else "free", "basic": basic, "premium_until": until,
            "deep_credits": credits}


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
    elif plan == "deep":
        t.update_item(Key=_key(email), UpdateExpression="ADD deep_credits :one",
                      ExpressionAttributeValues={":one": 1})
    else:
        cur = (t.get_item(Key=_key(email)).get("Item") or {}).get("premium_until")
        start = max(common.now_utc(), datetime.fromisoformat(cur)) if cur else common.now_utc()
        until_dt = (start + timedelta(days=PREMIUM_DAYS)).astimezone(timezone.utc)
        until = until_dt.isoformat()
        t.update_item(Key=_key(email), UpdateExpression="SET premium_until = :u, basic = :t",
                      ExpressionAttributeValues={":u": until, ":t": True})
        # renewal reminder 3 days before the pass ends (the worker sends it; stale ones are skipped)
        t.put_item(Item={"pk": f"remind#{(until_dt - timedelta(days=3)).date().isoformat()}", "sk": email, "until": until,
                         "ttl": int((until_dt + timedelta(days=7)).timestamp())})
    from . import activity
    activity.audit("payment", email, None, None, plan=plan, amount=amount, payment_id=payment_id, via=via)
    return get_plan(email)


def use_deep_credit(email: str) -> bool:
    """Atomically spend one paid deep answer. Admins don't need credits."""
    if auth.is_admin(email):
        return True
    t = common.alerts_table()
    try:
        t.update_item(Key=_key(email), UpdateExpression="ADD deep_credits :m",
                      ConditionExpression="deep_credits > :z",
                      ExpressionAttributeValues={":m": -1, ":z": 0})
        return True
    except t.meta.client.exceptions.ConditionalCheckFailedException:
        return False


def return_deep_credit(email: str) -> None:
    """Give a deep answer back when we couldn't deliver it (clarification, refusal, model failure)."""
    if auth.is_admin(email):
        return
    common.alerts_table().update_item(Key=_key(email), UpdateExpression="ADD deep_credits :one",
                                      ExpressionAttributeValues={":one": 1})


def set_comp(email: str, on: bool, by: str) -> None:
    """Give (or take back) free full access for an email, without touching anything they paid for."""
    email = email.strip().lower()
    t = common.alerts_table()
    if on:
        t.update_item(Key=_key(email), UpdateExpression="SET comp = :t, comp_by = :b, comp_at = :n",
                      ExpressionAttributeValues={":t": True, ":b": by, ":n": common.now_utc().isoformat()})
        t.put_item(Item={"pk": "comp#list", "sk": email, "by": by, "at": common.now_utc().isoformat()})
    else:
        t.update_item(Key=_key(email), UpdateExpression="REMOVE comp, comp_by, comp_at")
        t.delete_item(Key={"pk": "comp#list", "sk": email})
    from . import activity
    activity.audit("free_access_on" if on else "free_access_off", email, None, None, by=by)


def move_account(old: str, new: str) -> None:
    """An email change carries everything with it: the plan (merged with anything the new address already has), free
    access, the renewal reminder, this month's question count, chat history and phone notifications."""
    from boto3.dynamodb.conditions import Key
    old, new = old.strip().lower(), new.strip().lower()
    t = common.alerts_table()
    a = t.get_item(Key=_key(old)).get("Item")
    if a:
        b = t.get_item(Key=_key(new)).get("Item") or {}
        merged = {**{k: v for k, v in a.items() if k not in ("pk", "sk")},
                  **{k: v for k, v in b.items() if k not in ("pk", "sk")}, **_key(new)}
        merged["deep_credits"] = int(a.get("deep_credits", 0) or 0) + int(b.get("deep_credits", 0) or 0)
        for flag in ("basic", "comp"):
            if a.get(flag) or b.get(flag):
                merged[flag] = True
        ends = [datetime.fromisoformat(x) for x in (a.get("premium_until"), b.get("premium_until")) if x]
        if ends:
            merged["premium_until"] = max(ends).isoformat()
        t.put_item(Item=merged)
        t.delete_item(Key=_key(old))
        if ends and max(ends) - timedelta(days=3) > common.now_utc():
            until = max(ends)
            t.put_item(Item={"pk": f"remind#{(until - timedelta(days=3)).date().isoformat()}", "sk": new,
                             "until": until.isoformat(), "ttl": int((until + timedelta(days=7)).timestamp())})
    comp = t.get_item(Key={"pk": "comp#list", "sk": old}).get("Item")
    if comp:
        t.put_item(Item={**comp, "sk": new})
        t.delete_item(Key={"pk": "comp#list", "sk": old})
    month = common.now_utc().strftime("%Y-%m")
    used = t.get_item(Key={"pk": f"chatq#{old}", "sk": month}).get("Item")
    if used and int(used.get("count", 0) or 0):
        t.update_item(Key={"pk": f"chatq#{new}", "sk": month}, UpdateExpression="ADD #c :n SET #t = :ttl",
                      ExpressionAttributeNames={"#c": "count", "#t": "ttl"},
                      ExpressionAttributeValues={":n": int(used["count"]), ":ttl": int(used.get("ttl", 0) or 0)})
    for prefix in ("chat#", "push#"):  # chat history and notification devices
        kw = {"KeyConditionExpression": Key("pk").eq(f"{prefix}{old}")}
        while True:
            page = t.query(**kw)
            for item in page.get("Items", []):
                t.put_item(Item={**item, "pk": f"{prefix}{new}"})
                t.delete_item(Key={"pk": item["pk"], "sk": item["sk"]})
            if "LastEvaluatedKey" not in page:
                break
            kw["ExclusiveStartKey"] = page["LastEvaluatedKey"]
    from . import activity
    activity.audit("account_moved", new, None, None, old_email=old)


def comp_emails() -> list[str]:
    from boto3.dynamodb.conditions import Key
    t = common.alerts_table()
    kw = {"KeyConditionExpression": Key("pk").eq("comp#list")}
    out = []
    while True:
        page = t.query(**kw)
        out += [i["sk"] for i in page.get("Items", [])]
        if "LastEvaluatedKey" not in page:
            return out
        kw["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def due_reminders(today) -> list[dict]:
    """Pro passes ending in about 3 days whose owner hasn't extended them. Removes each reminder it returns."""
    from boto3.dynamodb.conditions import Key
    t = common.alerts_table()
    out = []
    for day in (today - timedelta(days=1), today):  # also catch a day the worker missed
        for item in t.query(KeyConditionExpression=Key("pk").eq(f"remind#{day.isoformat()}")).get("Items", []):
            t.delete_item(Key={"pk": item["pk"], "sk": item["sk"]})
            cur = (t.get_item(Key=_key(item["sk"])).get("Item") or {})
            if cur.get("comp") or cur.get("premium_until") != item.get("until"):
                continue  # extended, or given free access since
            out.append({"email": item["sk"], "until": item["until"]})
    return out
