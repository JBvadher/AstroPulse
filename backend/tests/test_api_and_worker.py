"""End-to-end handler tests against mocked DynamoDB (moto); emails run in dry-run mode."""
import json
from datetime import datetime, timezone

import boto3
import pytest
from moto import mock_aws

from engine import mailer


@pytest.fixture
def aws(monkeypatch):
    monkeypatch.setenv("USERS_TABLE", "Users")
    monkeypatch.setenv("ALERTS_TABLE", "Alerts")
    monkeypatch.setenv("LOGS_TABLE", "Logs")
    monkeypatch.setenv("ADMIN_EMAILS", "boss@example.com")
    monkeypatch.setenv("API_BASE_URL", "https://api.example.com")
    with mock_aws():
        ddb = boto3.client("dynamodb", region_name="ap-south-1")
        ddb.create_table(
            TableName="Users", BillingMode="PAY_PER_REQUEST",
            AttributeDefinitions=[{"AttributeName": "user_id", "AttributeType": "S"},
                                  {"AttributeName": "email", "AttributeType": "S"}],
            KeySchema=[{"AttributeName": "user_id", "KeyType": "HASH"}],
            GlobalSecondaryIndexes=[{"IndexName": "EmailIndex", "KeySchema": [{"AttributeName": "email", "KeyType": "HASH"}],
                                     "Projection": {"ProjectionType": "ALL"}}],
        )
        ddb.create_table(
            TableName="Alerts", BillingMode="PAY_PER_REQUEST",
            AttributeDefinitions=[{"AttributeName": "pk", "AttributeType": "S"}, {"AttributeName": "sk", "AttributeType": "S"}],
            KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}, {"AttributeName": "sk", "KeyType": "RANGE"}],
        )
        ddb.create_table(
            TableName="Logs", BillingMode="PAY_PER_REQUEST",
            AttributeDefinitions=[{"AttributeName": "pk", "AttributeType": "S"}, {"AttributeName": "sk", "AttributeType": "S"}],
            KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}, {"AttributeName": "sk", "KeyType": "RANGE"}],
        )
        import importlib

        from handlers import common
        importlib.reload(common)
        common.dynamodb.cache_clear()
        from handlers import (account, activity, admin, auth, register_chart, ses_events, transit_worker,
                              unsubscribe)
        for m in (activity, auth, account, admin, ses_events, register_chart, transit_worker, unsubscribe):
            importlib.reload(m)
        sent = []
        monkeypatch.setattr(activity, "send_email", lambda *a, **k: sent.append(a) or f"msg-{len(sent)}")
        yield {"register": register_chart, "worker": transit_worker, "unsub": unsubscribe, "sent": sent, "common": common,
               "auth": auth, "account": account, "admin": admin, "activity": activity, "ses": ses_events}


def api_event(body=None, method="POST", qs=None, raw=None, path="", token=None):
    return {
        "rawPath": path,
        "body": raw if raw is not None else (json.dumps(body) if body is not None else None),
        "queryStringParameters": qs,
        "requestContext": {"http": {"method": method, "sourceIp": "1.2.3.4"}, "domainName": "api.example.com"},
        "headers": {"authorization": f"Bearer {token}"} if token else {},
    }


BIRTH = {"name": "Asha", "email": "Asha@Example.com", "date": "1990-01-15", "time": "10:30",
         "latitude": 19.076, "longitude": 72.8777, "place": "Mumbai, India"}


def test_validation_errors(aws):
    r = aws["register"].handler(api_event({**BIRTH, "email": "nope"}), None)
    assert r["statusCode"] == 400 and "email" in json.loads(r["body"])["error"]
    r = aws["register"].handler(api_event({**BIRTH, "date": "1990-02-30"}), None)
    assert r["statusCode"] == 400


def test_full_lifecycle(aws):
    r = aws["register"].handler(api_event(BIRTH), None)
    assert r["statusCode"] == 201, r["body"]
    body = json.loads(r["body"])
    assert body["natal"]["birth"]["timezone"] == "Asia/Kolkata"   # resolved via timezonefinder
    assert body["natal"]["ashtakavarga"]["sav_total"] == 337
    assert "prastara" not in body["natal"]["ashtakavarga"]
    assert len(aws["sent"]) == 1 and aws["sent"][0][0] == "asha@example.com"
    uid = body["user_id"]
    user = aws["common"].users_table().get_item(Key={"user_id": uid})["Item"]
    assert user["status"] == "pending"

    # Pending users get no alerts
    now = datetime(2025, 3, 27, tzinfo=timezone.utc)
    stats = aws["worker"].handler({"now": now.isoformat()}, None)
    assert stats["users"] == 0

    # Confirm (double opt-in)
    r = aws["unsub"].confirm_handler(api_event(method="GET", qs={"u": uid, "t": user["token"]}), None)
    assert r["statusCode"] == 200
    assert aws["common"].users_table().get_item(Key={"user_id": uid})["Item"]["status"] == "active"

    # Worker sends one digest, then dedups on the next run
    stats = aws["worker"].handler({"now": now.isoformat()}, None)
    assert stats["emails"] == 1 and stats["events"] >= 1, stats
    to, subject, html_body, text, unsub = aws["sent"][-1]
    assert "Astro Pulse" in subject and "Saturn" in html_body
    for section in ("1. Event header", "2. The mechanics", "3. How it manifests", "4. Timeline",
                    "5. Tactical do", "6. Strict don", "7. Remedial"):
        assert section in text
    assert unsub.startswith("https://") and "/api/unsubscribe?u=" in unsub
    stats2 = aws["worker"].handler({"now": now.isoformat()}, None)
    assert stats2["emails"] == 0

    # Unsubscribe: GET shows a page only, POST (one-click) unsubscribes
    r = aws["unsub"].handler(api_event(method="GET", qs={"u": uid, "t": user["token"]}), None)
    assert r["statusCode"] == 200
    assert aws["common"].users_table().get_item(Key={"user_id": uid})["Item"]["status"] == "active"
    r = aws["unsub"].handler(api_event(method="POST", qs={"u": uid, "t": user["token"]}, raw="List-Unsubscribe=One-Click"), None)
    assert r["statusCode"] == 200
    assert aws["common"].users_table().get_item(Key={"user_id": uid})["Item"]["status"] == "unsubscribed"


def test_bad_token_rejected(aws):
    body = json.loads(aws["register"].handler(api_event(BIRTH), None)["body"])
    r = aws["unsub"].handler(api_event(method="POST", qs={"u": body["user_id"], "t": "wrong"}), None)
    assert r["statusCode"] == 404


def test_rate_limit(aws, monkeypatch):
    monkeypatch.setattr(aws["register"], "IP_LIMIT_PER_HOUR", 2)
    codes = [aws["register"].handler(api_event({**BIRTH, "email": f"u{i}@example.com"}), None)["statusCode"] for i in range(3)]
    assert codes == [201, 201, 429]


def test_preview_and_sky(aws):
    r = aws["register"].preview_handler(api_event({k: v for k, v in BIRTH.items() if k != "email"}), None)
    assert r["statusCode"] == 200
    body = json.loads(r["body"])
    assert body["transits"]["planets"]["Saturn"]["sav"] >= 0
    r = aws["register"].sky_handler(api_event(method="GET"), None)
    assert set(json.loads(r["body"])["planets"]) >= {"Sun", "Moon", "Rahu", "Ketu"}


def test_mime_has_one_click_unsubscribe():
    msg = mailer.build_mime("alerts@astro.example", "a@b.com", "Hi", "<p>x</p>", "x", "https://u/unsub")
    assert msg["List-Unsubscribe"] == "<https://u/unsub>"
    assert msg["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"


def test_reregister_pending_resends_instead_of_duplicating(aws):
    first = json.loads(aws["register"].handler(api_event(BIRTH), None)["body"])
    r = aws["register"].handler(api_event(BIRTH), None)
    second = json.loads(r["body"])
    assert r["statusCode"] == 200 and second["resent"] and second["user_id"] == first["user_id"]
    assert len(aws["sent"]) == 2
    items = aws["common"].users_table().scan()["Items"]
    assert len(items) == 1


def test_reregister_active_does_not_email(aws):
    body = json.loads(aws["register"].handler(api_event(BIRTH), None)["body"])
    tok = aws["common"].users_table().get_item(Key={"user_id": body["user_id"]})["Item"]["token"]
    aws["unsub"].confirm_handler(api_event(method="GET", qs={"u": body["user_id"], "t": tok}), None)
    r = json.loads(aws["register"].handler(api_event(BIRTH), None)["body"])
    assert r["status"] == "active" and r["email_sent"] is False and len(aws["sent"]) == 1


def test_unverified_recipient_reports_failure(aws, monkeypatch):
    def reject(*a, **k):
        raise Exception("MessageRejected: Email address is not verified. The following identities failed the check")
    monkeypatch.setattr(aws["activity"], "send_email", reject)
    r = json.loads(aws["register"].handler(api_event(BIRTH), None)["body"])
    assert r["email_sent"] is False and "couldn't email" in r["message"]


# ---------------------------------------------------------------- accounts & admin

def login(aws, email):
    r = aws["auth"].handler(api_event({"email": email}, path="/api/auth/start"), None)
    assert r["statusCode"] == 200, r["body"]
    code = aws["sent"][-1][3].split("Your code is ")[1][:6]
    r = aws["auth"].handler(api_event({"email": email, "code": "000000" if code != "000000" else "111111"},
                                      path="/api/auth/verify"), None)
    assert r["statusCode"] == 400
    r = aws["auth"].handler(api_event({"email": email, "code": code}, path="/api/auth/verify"), None)
    assert r["statusCode"] == 200, r["body"]
    return json.loads(r["body"])


def test_login_code_flow_and_session(aws):
    out = login(aws, "Asha@Example.com")
    assert out["email"] == "asha@example.com" and out["is_admin"] is False
    # codes are single-use
    r = aws["auth"].handler(api_event({"email": "asha@example.com", "code": "123456"}, path="/api/auth/verify"), None)
    assert r["statusCode"] == 400
    me = aws["account"].handler(api_event(method="GET", path="/api/me", token=out["token"]), None)
    assert me["statusCode"] == 200 and json.loads(me["body"])["charts"] == []
    assert aws["account"].handler(api_event(method="GET", path="/api/me", token="bogus"), None)["statusCode"] == 401
    aws["auth"].handler(api_event({}, path="/api/auth/logout", token=out["token"]), None)
    assert aws["account"].handler(api_event(method="GET", path="/api/me", token=out["token"]), None)["statusCode"] == 401


def test_code_attempts_are_limited(aws):
    aws["auth"].handler(api_event({"email": "a@example.com"}, path="/api/auth/start"), None)
    code = aws["sent"][-1][3].split("Your code is ")[1][:6]
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(5):
        aws["auth"].handler(api_event({"email": "a@example.com", "code": wrong}, path="/api/auth/verify"), None)
    r = aws["auth"].handler(api_event({"email": "a@example.com", "code": code}, path="/api/auth/verify"), None)
    assert r["statusCode"] == 400


def test_signed_in_registration_is_active_and_editable(aws):
    tok = login(aws, "asha@example.com")["token"]
    body = {k: v for k, v in BIRTH.items() if k != "email"}
    r = aws["register"].handler(api_event(body, token=tok), None)
    out = json.loads(r["body"])
    assert r["statusCode"] == 201 and out["status"] == "active", out
    assert "Confirm your email" not in aws["sent"][-1][2]
    uid = out["user_id"]
    charts = json.loads(aws["account"].handler(api_event(method="GET", path="/api/me", token=tok), None)["body"])["charts"]
    assert [c["user_id"] for c in charts] == [uid] and charts[0]["birth"]["place"] == "Mumbai, India"
    assert charts[0]["lagna"]

    p = f"/api/me/charts/{uid}"
    r = aws["account"].handler(api_event({"status": "paused", "min_severity": 7, "name": "Me"}, method="PATCH", path=p, token=tok), None)
    c = json.loads(r["body"])["chart"]
    assert c["status"] == "paused" and c["min_severity"] == 7 and c["name"] == "Me"
    r = aws["account"].handler(api_event({"time": "11:45"}, method="PATCH", path=p, token=tok), None)
    assert r["statusCode"] == 200 and json.loads(r["body"])["chart"]["birth"]["time"].startswith("11:45")
    full = aws["account"].handler(api_event(method="GET", path=p, token=tok), None)
    assert json.loads(full["body"])["natal"]["birth"]["time"].startswith("11:45")

    # someone else can't touch it
    other = login(aws, "eve@example.com")["token"]
    assert aws["account"].handler(api_event({"status": "active"}, method="PATCH", path=p, token=other), None)["statusCode"] == 404

    # change the receiving email
    r = aws["account"].handler(api_event({"new_email": "asha.new@example.com"}, path="/api/me/email/start", token=tok), None)
    assert r["statusCode"] == 200
    code = aws["sent"][-1][3].split("Your code is ")[1][:6]
    assert aws["sent"][-1][0] == "asha.new@example.com"
    r = aws["account"].handler(api_event({"new_email": "asha.new@example.com", "code": code}, path="/api/me/email/verify", token=tok), None)
    assert r["statusCode"] == 200 and json.loads(r["body"])["email"] == "asha.new@example.com"
    assert aws["common"].users_table().get_item(Key={"user_id": uid})["Item"]["email"] == "asha.new@example.com"
    me = json.loads(aws["account"].handler(api_event(method="GET", path="/api/me", token=tok), None)["body"])
    assert me["email"] == "asha.new@example.com" and len(me["charts"]) == 1

    r = aws["account"].handler(api_event(method="DELETE", path=p, token=tok), None)
    assert r["statusCode"] == 200 and not aws["common"].users_table().get_item(Key={"user_id": uid}).get("Item")


def test_admin_panel(aws, monkeypatch):
    r = aws["register"].handler(api_event(BIRTH), None)
    uid = json.loads(r["body"])["user_id"]
    user = aws["common"].users_table().get_item(Key={"user_id": uid})["Item"]
    aws["unsub"].confirm_handler(api_event(method="GET", qs={"u": uid, "t": user["token"]}), None)
    aws["worker"].handler({"now": datetime(2025, 3, 27, tzinfo=timezone.utc).isoformat()}, None)

    user_tok = login(aws, "asha@example.com")["token"]
    assert aws["admin"].handler(api_event(method="GET", path="/api/admin/overview", token=user_tok), None)["statusCode"] == 403
    admin = login(aws, "boss@example.com")
    assert admin["is_admin"] is True
    tok = admin["token"]
    ov = json.loads(aws["admin"].handler(api_event(method="GET", path="/api/admin/overview", token=tok), None)["body"])
    assert ov["totals"]["charts"] == 1 and ov["totals"]["by_status"] == {"active": 1}
    assert ov["emails_30d"]["by_kind"].get("welcome") == 1 and ov["emails_30d"]["by_kind"].get("code_login") == 2
    assert ov["recent_runs"] and ov["recent_runs"][0]["emails"] == 1

    subs = json.loads(aws["admin"].handler(api_event(method="GET", path="/api/admin/subscribers", token=tok), None)["body"])
    assert subs["subscribers"][0]["email"] == "asha@example.com" and subs["subscribers"][0]["alerts_sent"] >= 1
    det = json.loads(aws["admin"].handler(api_event(method="GET", path=f"/api/admin/subscribers/{uid}", token=tok), None)["body"])
    kinds = [h["kind"] for h in det["email_history"]]
    assert "welcome" in kinds and "alert_digest" in kinds and det["natal"]["lagna"]

    emails = json.loads(aws["admin"].handler(api_event(method="GET", path="/api/admin/emails", qs={"kind": "alert_digest"}, token=tok), None)["body"])["emails"]
    assert len(emails) == 1 and emails[0]["events"] and emails[0]["status"] == "sent" and "html_gz" not in emails[0]
    one = json.loads(aws["admin"].handler(api_event(method="GET", path="/api/admin/email",
                                                    qs={"pk": emails[0]["pk"], "sk": emails[0]["sk"]}, token=tok), None)["body"])
    assert "Saturn" in one["html"]
    audit = json.loads(aws["admin"].handler(api_event(method="GET", path="/api/admin/audit", token=tok), None)["body"])["audit"]
    assert {"signup", "chart_confirmed", "login", "login_code_sent"} <= {a["kind"] for a in audit}
    runs = json.loads(aws["admin"].handler(api_event(method="GET", path="/api/admin/runs", token=tok), None)["body"])["runs"]
    assert runs[0]["users"] == 1


def test_ses_bounce_marks_log_and_suppresses(aws):
    r = aws["register"].handler(api_event(BIRTH), None)
    uid = json.loads(r["body"])["user_id"]
    welcome = [e for e in aws["activity"].logs_table().scan()["Items"] if e.get("kind") == "welcome"][0]
    sns = {"Records": [{"Sns": {"Message": json.dumps({
        "eventType": "Bounce", "mail": {"messageId": welcome["message_id"], "destination": ["asha@example.com"]},
        "bounce": {"bounceType": "Permanent", "bounceSubType": "General"}})}}]}
    aws["ses"].handler(sns, None)
    log = aws["activity"].logs_table().get_item(Key={"pk": welcome["pk"], "sk": welcome["sk"]})["Item"]
    assert log["status"] == "bounced" and log["feedback"] == "Permanent/General"
    assert aws["common"].users_table().get_item(Key={"user_id": uid})["Item"]["status"] == "bounced"


def test_failed_email_is_logged(aws, monkeypatch):
    def boom(*a, **k):
        raise Exception("Throttling")
    monkeypatch.setattr(aws["activity"], "send_email", boom)
    aws["register"].handler(api_event(BIRTH), None)
    rows = [e for e in aws["activity"].logs_table().scan()["Items"] if e["pk"].startswith("email#")]
    assert rows[0]["status"] == "failed" and "Throttling" in rows[0]["error"]


def test_login_confirms_pending_charts(aws):
    uid = json.loads(aws["register"].handler(api_event(BIRTH), None)["body"])["user_id"]
    assert aws["common"].users_table().get_item(Key={"user_id": uid})["Item"]["status"] == "pending"
    login(aws, "asha@example.com")
    item = aws["common"].users_table().get_item(Key={"user_id": uid})["Item"]
    assert item["status"] == "active" and item["confirmed_at"]
