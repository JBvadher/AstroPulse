"""SES delivery feedback (via SNS): marks each logged email delivered / bounced /
complained / rejected / delayed, and stops alerts to addresses that bounce
permanently or complain."""
from __future__ import annotations

import json

from boto3.dynamodb.conditions import Key

from . import activity, common

STATUS = {"Delivery": "delivered", "Bounce": "bounced", "Complaint": "complaint", "Reject": "rejected",
          "DeliveryDelay": "delayed", "Send": None, "RenderingFailure": "failed"}


def handler(event, _context):
    for rec in event.get("Records", []):
        try:
            msg = json.loads(rec["Sns"]["Message"])
        except (KeyError, ValueError):
            continue
        etype = msg.get("eventType") or msg.get("notificationType")
        status = STATUS.get(etype)
        mail = msg.get("mail", {})
        mid = mail.get("messageId")
        if not status or not mid:
            continue
        ptr = activity.logs_table().get_item(Key={"pk": f"msg#{mid}", "sk": "msg"}).get("Item")
        detail = ""
        if etype == "Bounce":
            b = msg.get("bounce", {})
            detail = f"{b.get('bounceType')}/{b.get('bounceSubType')}"
        elif etype == "Complaint":
            detail = msg.get("complaint", {}).get("complaintFeedbackType", "")
        if ptr:
            activity.logs_table().update_item(
                Key={"pk": ptr["log_pk"], "sk": ptr["log_sk"]},
                UpdateExpression="SET #s = :s, feedback_at = :t, feedback = :d",
                ExpressionAttributeNames={"#s": "status"},
                ExpressionAttributeValues={":s": status, ":t": common.now_utc().isoformat(), ":d": detail or etype},
            )
        permanent = (etype == "Bounce" and msg.get("bounce", {}).get("bounceType") == "Permanent") or etype == "Complaint"
        if permanent:
            for rcpt in mail.get("destination", []):
                _suppress(rcpt.lower(), status, detail)
        if etype in ("Bounce", "Complaint", "Reject"):
            activity.audit(f"email_{status}", ", ".join(mail.get("destination", [])), detail=detail, message_id=mid)
    return {"ok": True}


def _suppress(email: str, status: str, reason: str):
    users = common.users_table()
    for c in users.query(IndexName="EmailIndex", KeyConditionExpression=Key("email").eq(email))["Items"]:
        if c.get("status") in ("active", "pending", "paused"):
            users.update_item(Key={"user_id": c["user_id"]}, UpdateExpression="SET #s = :s, bounce_reason = :r",
                              ExpressionAttributeNames={"#s": "status"},
                              ExpressionAttributeValues={":s": status, ":r": reason or status})
