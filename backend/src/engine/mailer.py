"""Amazon SES (v2) dispatcher: multipart HTML + plain text with RFC 8058
one-click List-Unsubscribe headers (required by Gmail/Yahoo bulk-sender rules)."""
from __future__ import annotations

import logging
import os
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr, make_msgid

log = logging.getLogger(__name__)


def build_mime(sender: str, to: str, subject: str, html_body: str, text_body: str,
               unsubscribe_url: str | None = None, sender_name: str = "Astro Pulse") -> MIMEMultipart:
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = formataddr((sender_name, sender))
    msg["To"] = to
    msg["Message-ID"] = make_msgid(domain=sender.split("@")[-1])
    if unsubscribe_url:
        msg["List-Unsubscribe"] = f"<{unsubscribe_url}>"
        msg["List-Unsubscribe-Post"] = "List-Unsubscribe=One-Click"
    msg.attach(MIMEText(text_body, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))
    return msg


def send_email(to: str, subject: str, html_body: str, text_body: str, unsubscribe_url: str | None = None) -> str | None:
    """Send via SES. With EMAIL_DRY_RUN=true the message is only logged (local dev/tests).
    Returns the SES MessageId (or None for dry runs)."""
    sender = os.environ.get("SENDER_EMAIL", "alerts@example.com")
    msg = build_mime(sender, to, subject, html_body, text_body, unsubscribe_url)
    if os.environ.get("EMAIL_DRY_RUN", "false").lower() == "true":
        log.info("DRY RUN email to=%s subject=%s bytes=%d", to, subject, len(msg.as_bytes()))
        return None
    import boto3

    ses = boto3.client("sesv2")
    kwargs = {
        "FromEmailAddress": sender,
        "Destination": {"ToAddresses": [to]},
        "Content": {"Raw": {"Data": msg.as_bytes()}},
    }
    cs = os.environ.get("SES_CONFIGURATION_SET")
    if cs:
        kwargs["ConfigurationSetName"] = cs
    resp = ses.send_email(**kwargs)
    return resp.get("MessageId")
