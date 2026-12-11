"""GET /api/unsubscribe  – confirmation page (link scanners can't unsubscribe people by prefetching).
POST /api/unsubscribe – performs the opt-out (form button and RFC 8058 one-click).
GET /api/confirm      – double opt-in confirmation that activates alerts."""
from __future__ import annotations

import html
import hmac

from . import activity, common


def _load(params: dict):
    uid, tok = params.get("u", ""), params.get("t", "")
    if not uid or not tok or len(uid) > 64 or len(tok) > 64:
        return None
    item = common.users_table().get_item(Key={"user_id": uid}).get("Item")
    if not item or not hmac.compare_digest(str(item.get("token", "")), tok):
        return None
    return item


def handler(event, _context):
    method = event.get("requestContext", {}).get("http", {}).get("method", "GET").upper()
    params = common.form_params(event)
    item = _load(params)
    if not item:
        return common.html_page("Link not valid", "<p>This unsubscribe link is invalid or has expired.</p>", 404)
    if method == "GET":
        u, t = html.escape(params["u"]), html.escape(params["t"])
        return common.html_page(
            "Unsubscribe from Astro Pulse",
            f"<p>Stop all transit alerts for <b>{html.escape(item['email'])}</b>"
            f"{' (' + html.escape(item.get('name') or '') + ')' if item.get('name') else ''}?</p>"
            f"<form method='post'><input type='hidden' name='u' value='{u}'><input type='hidden' name='t' value='{t}'>"
            f"<button type='submit'>Unsubscribe</button></form>")
    common.users_table().update_item(
        Key={"user_id": item["user_id"]},
        UpdateExpression="SET #s = :s, unsubscribed_at = :t",
        ExpressionAttributeNames={"#s": "status"},
        ExpressionAttributeValues={":s": "unsubscribed", ":t": common.now_utc().isoformat()},
    )
    activity.audit("unsubscribed", item["email"], item["user_id"], common.client_ip(event))
    return common.html_page("You're unsubscribed", "<p>You will no longer receive Astro Pulse transit alerts for this chart.</p>")


def confirm_handler(event, _context):
    item = _load(common.query_params(event))
    if not item:
        return common.html_page("Link not valid", "<p>This confirmation link is invalid.</p>", 404)
    if item.get("status") == "unsubscribed":
        return common.html_page("Unsubscribed", "<p>This chart was unsubscribed. Register again to resume alerts.</p>")
    common.users_table().update_item(
        Key={"user_id": item["user_id"]},
        UpdateExpression="SET #s = :s, confirmed_at = :t",
        ExpressionAttributeNames={"#s": "status"},
        ExpressionAttributeValues={":s": "active", ":t": common.now_utc().isoformat()},
    )
    if item.get("status") != "active":
        activity.audit("chart_confirmed", item["email"], item["user_id"], common.client_ip(event), via="link")
    return common.html_page("Alerts activated ✨",
                            "<p>Your chart is now being tracked. You'll receive an email whenever a significant transit is about to activate it.</p>")
