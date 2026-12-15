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
        from handlers import (account, activity, admin, auth, payments, plans, push, register_chart, ses_events,
                              transit_worker, unsubscribe)
        for m in (activity, auth, plans, push, payments, account, admin, ses_events, register_chart, transit_worker, unsubscribe):
            importlib.reload(m)
        sent = []
        monkeypatch.setattr(activity, "send_email", lambda *a, **k: sent.append(a) or f"msg-{len(sent)}")
        yield {"register": register_chart, "worker": transit_worker, "unsub": unsubscribe, "sent": sent, "common": common,
               "auth": auth, "account": account, "admin": admin, "activity": activity, "ses": ses_events,
               "plans": plans, "pay": payments, "push": push}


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


def reg(aws, email="asha@example.com", plan="basic", **over):
    """Log in (the form needs an account), optionally buy a plan, then save the chart."""
    tok = login(aws, email)["token"]
    if plan != "free":
        aws["plans"].grant(email, plan, f"pay_{email}_{plan}", aws["plans"].PRICES[plan], "test")
    body = {**{k: v for k, v in BIRTH.items() if k != "email"}, **over}
    r = aws["register"].handler(api_event(body, token=tok), None)
    return r, tok


def test_validation_errors(aws):
    r, tok = reg(aws, date="1990-02-30")
    assert r["statusCode"] == 400
    r = aws["register"].handler(api_event({**BIRTH}), None)
    assert r["statusCode"] == 401  # no form without logging in


def test_full_lifecycle(aws):
    r, _ = reg(aws)
    assert r["statusCode"] == 201, r["body"]
    body = json.loads(r["body"])
    assert body["natal"]["birth"]["timezone"] == "Asia/Kolkata"   # resolved via timezonefinder
    assert body["natal"]["ashtakavarga"]["sav_total"] == 337
    assert "prastara" not in body["natal"]["ashtakavarga"]
    assert aws["sent"][-1][0] == "asha@example.com" and body["status"] == "active"
    uid = body["user_id"]
    user = aws["common"].users_table().get_item(Key={"user_id": uid})["Item"]

    # Worker sends one digest, then dedups on the next run
    now = datetime(2025, 3, 27, tzinfo=timezone.utc)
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


def test_free_plan_saves_chart_with_alerts_off(aws):
    r, tok = reg(aws, plan="free")
    out = json.loads(r["body"])
    assert r["statusCode"] == 201 and out["status"] == "paused" and out["plan"] == "free"
    ups = out["upcoming"]
    if len(ups) > 1:
        assert ups[0]["analysis"] and ups[1]["analysis"] is None and ups[1]["locked"]
    p = f"/api/me/charts/{out['user_id']}"
    r = aws["account"].handler(api_event({"status": "active"}, method="PATCH", path=p, token=tok), None)
    assert r["statusCode"] == 402
    # a free chart that is somehow active still gets no alerts
    aws["common"].users_table().update_item(Key={"user_id": out["user_id"]}, UpdateExpression="SET #s = :s",
                                            ExpressionAttributeNames={"#s": "status"}, ExpressionAttributeValues={":s": "active"})
    stats = aws["worker"].handler({"now": datetime(2025, 3, 27, tzinfo=timezone.utc).isoformat()}, None)
    assert stats["emails"] == 0 and stats["skipped_free"] == 1
    # paying unlocks it
    aws["plans"].grant("asha@example.com", "basic", "pay_1", 5100, "test")
    r = aws["account"].handler(api_event({"status": "active"}, method="PATCH", path=p, token=tok), None)
    assert r["statusCode"] == 200


def test_bad_token_rejected(aws):
    body = json.loads(reg(aws)[0]["body"])
    r = aws["unsub"].handler(api_event(method="POST", qs={"u": body["user_id"], "t": "wrong"}), None)
    assert r["statusCode"] == 404


def test_rate_limit(aws, monkeypatch):
    monkeypatch.setattr(aws["register"], "IP_LIMIT_PER_HOUR", 2)
    codes = [reg(aws, email=f"u{i}@example.com")[0]["statusCode"] for i in range(3)]
    assert codes == [201, 201, 429]


def test_preview_and_sky(aws):
    preview = {k: v for k, v in BIRTH.items() if k != "email"}
    assert aws["register"].preview_handler(api_event(preview), None)["statusCode"] == 401
    tok = login(aws, "asha@example.com")["token"]
    r = aws["register"].preview_handler(api_event(preview, token=tok), None)
    assert r["statusCode"] == 200
    body = json.loads(r["body"])
    assert body["transits"]["planets"]["Saturn"]["sav"] >= 0 and body["plan"] == "free"
    assert all(e["analysis"] is None for e in body["upcoming"][1:])
    # life readings: the free plan gets a teaser only; the details are never sent
    life = body["life"]
    assert set(life) == {"career", "money", "love"} and all(v["locked"] for v in life.values())
    assert "windows" not in life["career"] and "timeline" not in life["love"] and "evidence" not in life["money"]


def test_paid_plan_gets_full_life_readings(aws):
    out = json.loads(reg(aws, plan="basic")[0]["body"])
    life = out["life"]
    assert not any(v.get("locked") for v in life.values())
    assert life["career"]["windows"] and life["career"]["timeline"] and life["love"]["ranked"][0]["name"] == "Nature"
    assert life["money"]["ranked"][0]["fit"] == "Main source"
    r = aws["register"].sky_handler(api_event(method="GET"), None)
    assert set(json.loads(r["body"])["planets"]) >= {"Sun", "Moon", "Rahu", "Ketu"}


def test_mime_has_one_click_unsubscribe():
    msg = mailer.build_mime("alerts@astro.example", "a@b.com", "Hi", "<p>x</p>", "x", "https://u/unsub")
    assert msg["List-Unsubscribe"] == "<https://u/unsub>"
    assert msg["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"


def test_reregister_active_does_not_email(aws):
    r, tok = reg(aws)
    n = len(aws["sent"])
    body = {k: v for k, v in BIRTH.items() if k != "email"}
    out = json.loads(aws["register"].handler(api_event(body, token=tok), None)["body"])
    assert out["status"] == "active" and out["email_sent"] is False and len(aws["sent"]) == n
    assert len(aws["common"].users_table().scan()["Items"]) == 1


def test_unverified_recipient_reports_failure(aws, monkeypatch):
    tok = login(aws, "asha@example.com")["token"]
    def reject(*a, **k):
        raise Exception("MessageRejected: Email address is not verified. The following identities failed the check")
    monkeypatch.setattr(aws["activity"], "send_email", reject)
    body = {k: v for k, v in BIRTH.items() if k != "email"}
    r = json.loads(aws["register"].handler(api_event(body, token=tok), None)["body"])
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


def test_wrong_codes_are_capped_per_address_per_day(aws, monkeypatch):
    """Requesting fresh codes doesn't give unlimited guesses: after the daily cap even the right code is refused."""
    monkeypatch.setattr(aws["auth"], "VERIFY_FAILS_PER_DAY", 6)
    verify = lambda code: aws["auth"].handler(api_event({"email": "a@example.com", "code": code}, path="/api/auth/verify"), None)
    for _ in range(2):
        aws["auth"].handler(api_event({"email": "a@example.com"}, path="/api/auth/start"), None)
        code = aws["sent"][-1][3].split("Your code is ")[1][:6]
        wrong = "000000" if code != "000000" else "111111"
        assert [verify(wrong)["statusCode"] for _ in range(3)] == [400, 400, 400]
    aws["auth"].handler(api_event({"email": "a@example.com"}, path="/api/auth/start"), None)
    code = aws["sent"][-1][3].split("Your code is ")[1][:6]
    assert verify(code)["statusCode"] == 429
    # other addresses are unaffected
    assert login(aws, "b@example.com")["email"] == "b@example.com"


def test_reviewer_test_account_signs_in_with_password(aws, monkeypatch):
    pw = "Review-Pass-1234"
    monkeypatch.setenv("REVIEWER_EMAIL", "Review+Rzp@Example.com")
    monkeypatch.setenv("REVIEWER_PASSWORD", pw)
    # even if it were listed as an admin by mistake, it never gets admin rights
    monkeypatch.setenv("ADMIN_EMAILS", "boss@example.com,review+rzp@example.com")
    before = len(aws["sent"])
    r = aws["auth"].handler(api_event({"email": "review+rzp@example.com"}, path="/api/auth/start"), None)
    assert r["statusCode"] == 200 and json.loads(r["body"])["password"] is True
    assert len(aws["sent"]) == before  # no code is emailed
    wrong = aws["auth"].handler(api_event({"email": "review+rzp@example.com", "password": "wrong-password-0"},
                                          path="/api/auth/verify"), None)
    assert wrong["statusCode"] == 400
    assert aws["auth"].handler(api_event({"email": "review+rzp@example.com", "code": "123456"},
                                         path="/api/auth/verify"), None)["statusCode"] == 400
    ok = aws["auth"].handler(api_event({"email": "Review+Rzp@example.com", "password": pw}, path="/api/auth/verify"), None)
    out = json.loads(ok["body"])
    assert ok["statusCode"] == 200 and out["email"] == "review+rzp@example.com" and out["is_admin"] is False
    tok = out["token"]
    assert aws["admin"].handler(api_event(method="GET", path="/api/admin/overview", token=tok), None)["statusCode"] == 403
    me = json.loads(aws["account"].handler(api_event(method="GET", path="/api/me", token=tok), None)["body"])
    assert me["is_admin"] is False and me["plan"]["level"] == "free"  # reaches checkout like any new customer
    # it can't change its email, and no account can move onto it
    r = aws["account"].handler(api_event({"new_email": "me@example.com"}, path="/api/me/email/start", token=tok), None)
    assert r["statusCode"] == 403
    user = login(aws, "asha@example.com")["token"]
    r = aws["account"].handler(api_event({"new_email": "review+rzp@example.com"}, path="/api/me/email/start", token=user), None)
    assert r["statusCode"] == 403
    assert login(aws, "boss@example.com")["is_admin"] is True  # everyone else still uses emailed codes


def test_reviewer_account_is_off_without_a_strong_password(aws, monkeypatch):
    monkeypatch.setenv("REVIEWER_EMAIL", "review@example.com")
    monkeypatch.setenv("REVIEWER_PASSWORD", "short")
    assert aws["auth"].handler(api_event({"email": "review@example.com"}, path="/api/auth/start"), None)["statusCode"] == 403
    r = aws["auth"].handler(api_event({"email": "review@example.com", "password": "short"}, path="/api/auth/verify"), None)
    assert r["statusCode"] == 400


def test_reviewer_password_guesses_are_rate_limited(aws, monkeypatch):
    monkeypatch.setenv("REVIEWER_EMAIL", "review@example.com")
    monkeypatch.setenv("REVIEWER_PASSWORD", "Review-Pass-1234")
    codes = [aws["auth"].handler(api_event({"email": "review@example.com", "password": f"guess-{i:08d}"},
                                           path="/api/auth/verify"), None)["statusCode"] for i in range(21)]
    assert codes[:20] == [400] * 20 and codes[20] == 429


def test_signed_in_registration_is_active_and_editable(aws):
    tok = login(aws, "asha@example.com")["token"]
    aws["plans"].grant("asha@example.com", "basic", "pay_a", 5100, "test")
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
    # what she paid for follows her to the new address
    assert me["plan"]["level"] == "basic" and aws["plans"].get_plan("asha@example.com")["level"] == "free"

    r = aws["account"].handler(api_event(method="DELETE", path=p, token=tok), None)
    assert r["statusCode"] == 200 and not aws["common"].users_table().get_item(Key={"user_id": uid}).get("Item")


def test_email_change_moves_plan_chat_and_devices(aws):
    plans, t = aws["plans"], aws["common"].alerts_table()
    plans.grant("old@example.com", "premium", "pay_p", 15100, "test")
    plans.grant("old@example.com", "deep", "pay_d", 9900, "test")
    plans.grant("new@example.com", "deep", "pay_d2", 9900, "test")  # the new address already had a credit
    month = aws["common"].now_utc().strftime("%Y-%m")
    t.put_item(Item={"pk": "chatq#old@example.com", "sk": month, "count": 3})
    t.put_item(Item={"pk": "chat#old@example.com", "sk": "2026-12-01T10:00:00#a", "question": "Will I pass?"})
    t.put_item(Item={"pk": "push#old@example.com", "sk": "abc", "sub": "{}"})
    plans.move_account("old@example.com", "New@Example.com")
    p = plans.get_plan("new@example.com")
    assert p["level"] == "premium" and p["deep_credits"] == 2 and plans.get_plan("old@example.com")["level"] == "free"
    assert int(t.get_item(Key={"pk": "chatq#new@example.com", "sk": month})["Item"]["count"]) == 3  # no fresh allowance
    assert t.get_item(Key={"pk": "chat#new@example.com", "sk": "2026-12-01T10:00:00#a"}).get("Item")
    assert not t.get_item(Key={"pk": "chat#old@example.com", "sk": "2026-12-01T10:00:00#a"}).get("Item")
    assert t.get_item(Key={"pk": "push#new@example.com", "sk": "abc"}).get("Item")


def test_admin_panel(aws, monkeypatch):
    r, _ = reg(aws)
    uid = json.loads(r["body"])["user_id"]
    aws["worker"].handler({"now": datetime(2025, 3, 27, tzinfo=timezone.utc).isoformat()}, None)

    user_tok = login(aws, "asha@example.com")["token"]
    assert aws["admin"].handler(api_event(method="GET", path="/api/admin/overview", token=user_tok), None)["statusCode"] == 403
    admin = login(aws, "boss@example.com")
    assert admin["is_admin"] is True
    tok = admin["token"]
    ov = json.loads(aws["admin"].handler(api_event(method="GET", path="/api/admin/overview", token=tok), None)["body"])
    assert ov["totals"]["charts"] == 1 and ov["totals"]["by_status"] == {"active": 1}
    assert ov["emails_30d"]["by_kind"].get("welcome") == 1 and ov["emails_30d"]["by_kind"].get("code_login") == 3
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
    assert {"signup", "payment", "login", "login_code_sent"} <= {a["kind"] for a in audit}
    runs = json.loads(aws["admin"].handler(api_event(method="GET", path="/api/admin/runs", token=tok), None)["body"])["runs"]
    assert runs[0]["users"] == 1


def test_ses_bounce_marks_log_and_suppresses(aws):
    r, _ = reg(aws)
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
    tok = login(aws, "asha@example.com")["token"]
    monkeypatch.setattr(aws["activity"], "send_email", boom)
    aws["register"].handler(api_event({k: v for k, v in BIRTH.items() if k != "email"}, token=tok), None)
    rows = [e for e in aws["activity"].logs_table().scan()["Items"] if e["pk"].startswith("email#") and e["kind"] == "welcome"]
    assert rows[0]["status"] == "failed" and "Throttling" in rows[0]["error"]


def _pending(aws, email):
    aws["common"].users_table().put_item(Item={"user_id": "u-" + email, "email": email, "status": "pending", "token": "t"})
    return "u-" + email


def test_login_confirms_pending_charts(aws):
    free, paid = _pending(aws, "free@example.com"), _pending(aws, "paid@example.com")
    aws["plans"].grant("paid@example.com", "basic", "pay_p", 5100, "test")
    login(aws, "free@example.com")
    login(aws, "paid@example.com")
    get = lambda u: aws["common"].users_table().get_item(Key={"user_id": u})["Item"]
    assert get(free)["status"] == "paused" and get(paid)["status"] == "active" and get(paid)["confirmed_at"]


# ---------------------------------------------------------------- payments & push

def _sig(secret, msg):
    import hashlib, hmac
    return hmac.new(secret.encode(), msg.encode(), hashlib.sha256).hexdigest()


def test_checkout_verify_and_webhook(aws, monkeypatch):
    pay = aws["pay"]
    monkeypatch.setattr(pay, "KEY_ID", "rzp_test_x")
    monkeypatch.setattr(pay, "KEY_SECRET", "sek")
    monkeypatch.setattr(pay, "WEBHOOK_SECRET", "whsek")
    orders = {}
    def fake(method, path, body=None):
        if method == "POST":
            orders["order_1"] = {"id": "order_1", "amount": body["amount"], "notes": body["notes"], "status": "created", "amount_paid": 0}
            return orders["order_1"]
        return orders[path.split("/")[-1]]
    monkeypatch.setattr(pay, "_rzp", fake)
    tok = login(aws, "asha@example.com")["token"]
    plan = json.loads(pay.handler(api_event(method="GET", path="/api/me/plan", token=tok), None)["body"])
    assert plan["level"] == "free" and plan["payments_enabled"] and plan["prices"]["basic"] == 5100
    r = pay.handler(api_event({"plan": "premium"}, path="/api/pay/order", token=tok), None)
    o = json.loads(r["body"])
    assert r["statusCode"] == 200 and o["amount"] == 15100 and o["key_id"] == "rzp_test_x"

    # a forged signature is refused
    bad = {"razorpay_order_id": "order_1", "razorpay_payment_id": "pay_1", "razorpay_signature": "nope"}
    assert pay.handler(api_event(bad, path="/api/pay/verify", token=tok), None)["statusCode"] == 400
    orders["order_1"].update(status="paid", amount_paid=15100)
    good = {**bad, "razorpay_signature": _sig("sek", "order_1|pay_1")}
    r = json.loads(pay.handler(api_event(good, path="/api/pay/verify", token=tok), None)["body"])
    assert r["level"] == "premium" and r["premium_until"]
    first_until = r["premium_until"]

    # the webhook for the same payment does not extend twice
    hook = json.dumps({"event": "order.paid", "payload": {"payment": {"entity": {"id": "pay_1", "order_id": "order_1"}},
                                                         "order": {"entity": orders["order_1"]}}})
    ev = {**api_event(path="/api/pay/webhook", raw=hook), "headers": {"X-Razorpay-Signature": _sig("whsek", hook)}}
    assert pay.handler(ev, None)["statusCode"] == 200
    assert aws["plans"].get_plan("asha@example.com")["premium_until"] == first_until
    ev["headers"]["X-Razorpay-Signature"] = "forged"
    assert pay.handler(ev, None)["statusCode"] == 401
    # a second month stacks on top
    aws["plans"].grant("asha@example.com", "premium", "pay_2", 15100, "test")
    assert aws["plans"].get_plan("asha@example.com")["premium_until"] > first_until
    # someone else cannot claim this payment
    other = login(aws, "eve@example.com")["token"]
    assert pay.handler(api_event(good, path="/api/pay/verify", token=other), None)["statusCode"] == 403


def test_admin_is_always_premium(aws):
    assert aws["plans"].level_of("boss@example.com") == "premium"


def test_push_keys_subscribe_and_send(aws, monkeypatch):
    pay, push = aws["pay"], aws["push"]
    push._cache.clear()
    k1 = json.loads(pay.handler(api_event(method="GET", path="/api/push/key"), None)["body"])["public_key"]
    push._cache.clear()
    assert push.keys()["public"] == k1 and len(k1) > 80  # stored once, reused
    tok = login(aws, "asha@example.com")["token"]
    sub = {"endpoint": "https://fcm.googleapis.com/fcm/send/abc", "keys": {"p256dh": "p", "auth": "a"}}
    assert pay.handler(api_event({"subscription": sub}, path="/api/push/subscribe", token=tok), None)["statusCode"] == 200
    calls = []
    import pywebpush
    monkeypatch.setattr(pywebpush, "webpush", lambda *a, **k: calls.append((a, k)))
    assert push.send("asha@example.com", "Saturn enters Pisces", "Big shift") == 1
    assert json.loads(calls[0][0][1])["title"] == "Saturn enters Pisces"
    pay.handler(api_event({"endpoint": sub["endpoint"]}, path="/api/push/unsubscribe", token=tok), None)
    assert push.subscriptions("asha@example.com") == []


def test_push_only_accepts_browser_push_services(aws, monkeypatch):
    pay, push = aws["pay"], aws["push"]
    tok = login(aws, "asha@example.com")["token"]

    def sub(endpoint):
        r = pay.handler(api_event({"subscription": {"endpoint": endpoint, "keys": {"p256dh": "p", "auth": "a"}}},
                                  path="/api/push/subscribe", token=tok), None)
        return r["statusCode"]

    for bad in ("https://evil.example.com/x", "https://fcm.googleapis.com.evil.com/x", "http://fcm.googleapis.com/x",
                "https://user@fcm.googleapis.com/x", "https://fcm.googleapis.com:8443/x", "https://169.254.169.254/x",
                "https://notify.windows.com.evil.io/x", "javascript:alert(1)"):
        assert sub(bad) == 400, bad
    for good in ("https://wns2-par02p.notify.windows.com/w/?token=abc", "https://web.push.apple.com/QF1",
                 "https://updates.push.services.mozilla.com/wpush/v2/abc"):
        assert sub(good) == 200, good
    monkeypatch.setattr(push, "MAX_DEVICES", 4)
    assert sub("https://fcm.googleapis.com/fcm/send/4") == 200
    assert sub("https://fcm.googleapis.com/fcm/send/5") == 400  # device cap
    assert sub("https://web.push.apple.com/QF1") == 200  # re-subscribing an existing device is fine


def test_admin_free_access_for_friends(aws):
    reg(aws, email="friend@example.com", plan="free")
    admin_tok = login(aws, "boss@example.com")["token"]
    ev = lambda body=None, method="GET": api_event(body, method=method, path="/api/admin/access", token=admin_tok)
    people = json.loads(aws["admin"].handler(ev(), None)["body"])["people"]
    assert {"email": "friend@example.com", "level": "free"}.items() <= next(p for p in people if p["email"] == "friend@example.com").items()
    r = aws["admin"].handler(ev({"emails": ["friend@example.com", "Aunt@Example.com"], "free": True}, "POST"), None)
    assert r["statusCode"] == 200
    assert aws["plans"].get_plan("friend@example.com")["level"] == "premium"
    assert aws["plans"].get_plan("aunt@example.com")["comp"] is True  # works before they sign up
    people = {p["email"]: p for p in json.loads(aws["admin"].handler(ev(), None)["body"])["people"]}
    assert people["aunt@example.com"]["comp"] and people["friend@example.com"]["level"] == "premium"
    aws["admin"].handler(ev({"emails": ["friend@example.com"], "free": False}, "POST"), None)
    assert aws["plans"].get_plan("friend@example.com")["level"] == "free"
    assert aws["admin"].handler(ev({"emails": ["not-an-email"], "free": True}, "POST"), None)["statusCode"] == 400
    user_tok = login(aws, "friend@example.com")["token"]
    assert aws["admin"].handler(api_event({"emails": ["x@y.com"]}, path="/api/admin/access", token=user_tok), None)["statusCode"] == 403


def test_pro_renewal_reminder(aws):
    from datetime import timedelta
    aws["plans"].grant("asha@example.com", "premium", "pay_r1", 15100, "test")
    until = datetime.fromisoformat(aws["plans"].get_plan("asha@example.com")["premium_until"])
    day = until - timedelta(days=3)
    n = len(aws["sent"])
    stats = aws["worker"].handler({"now": day.isoformat()}, None)
    assert stats["pro_reminders"] == 1 and aws["sent"][-1][0] == "asha@example.com" and "Pro" in aws["sent"][-1][1]
    assert aws["worker"].handler({"now": day.isoformat()}, None)["pro_reminders"] == 0  # once only
    # an extended pass skips the stale reminder
    aws["plans"].grant("bob@example.com", "premium", "pay_b1", 15100, "test")
    u1 = datetime.fromisoformat(aws["plans"].get_plan("bob@example.com")["premium_until"])
    aws["plans"].grant("bob@example.com", "premium", "pay_b2", 15100, "test")
    assert aws["worker"].handler({"now": (u1 - timedelta(days=3)).isoformat()}, None)["pro_reminders"] == 0
    assert len([s for s in aws["sent"][n:] if s[0] == "bob@example.com"]) == 0


# --- accounts: people without charts, automatic saving, alerts switched on by paying ---------------------------

def _admin_get(aws, path):
    tok = login(aws, "boss@example.com")["token"]
    r = aws["admin"].handler(api_event(method="GET", path=path, token=tok), None)
    assert r["statusCode"] == 200, r["body"]
    return json.loads(r["body"])


def test_people_who_paid_or_logged_in_without_a_chart_are_listed(aws):
    login(aws, "nochart@example.com")  # logged in, never saved a chart
    aws["plans"].grant("payer@example.com", "premium", "pay_x", 15100, "test")  # paid, no chart
    reg(aws, email="saver@example.com", plan="free")
    people = {p["email"]: p for p in _admin_get(aws, "/api/admin/access")["people"]}
    assert people["nochart@example.com"]["charts"] == 0 and people["nochart@example.com"]["level"] == "free"
    assert people["nochart@example.com"]["logins"] == 1 and people["nochart@example.com"]["last_seen"]
    assert people["payer@example.com"]["level"] == "premium" and people["payer@example.com"]["charts"] == 0
    assert people["saver@example.com"]["charts"] == 1 and people["saver@example.com"]["alerts_on"] == 0
    subs = _admin_get(aws, "/api/admin/subscribers")
    assert {"nochart@example.com", "payer@example.com", "saver@example.com"} <= {p["email"] for p in subs["people"]}
    assert [s["email"] for s in subs["subscribers"]] == ["saver@example.com"]


def test_accounts_from_before_the_people_index_are_backfilled(aws):
    # an older account: a plan record and an audit login, but no people row
    aws["common"].alerts_table().put_item(Item={"pk": "plan#old@example.com", "sk": "plan", "basic": True})
    aws["activity"].audit("login", "older@example.com", ip="1.2.3.4")
    people = {p["email"]: p for p in _admin_get(aws, "/api/admin/access")["people"]}
    assert people["old@example.com"]["level"] == "basic"
    assert people["older@example.com"]["level"] == "free" and people["older@example.com"]["last_seen"]


def test_paying_switches_alerts_on_for_saved_charts(aws):
    r, tok = reg(aws, plan="free")
    out = json.loads(r["body"])
    assert out["status"] == "paused" and out["saved"] is True
    aws["plans"].grant("asha@example.com", "premium", "pay_9", 15100, "test")
    item = aws["common"].users_table().get_item(Key={"user_id": out["user_id"]})["Item"]
    assert item["status"] == "active"
    # a deep-answer credit is not a plan and changes nothing
    aws["common"].users_table().update_item(Key={"user_id": out["user_id"]}, UpdateExpression="SET #s = :s",
                                            ExpressionAttributeNames={"#s": "status"}, ExpressionAttributeValues={":s": "paused"})
    aws["plans"].grant("asha@example.com", "deep", "pay_10", 9900, "test")
    assert aws["common"].users_table().get_item(Key={"user_id": out["user_id"]})["Item"]["status"] == "paused"
    # free access from the admin switches them on too
    aws["plans"].set_comp("asha@example.com", True, "boss@example.com")
    assert aws["common"].users_table().get_item(Key={"user_id": out["user_id"]})["Item"]["status"] == "active"


def test_unsubscribed_charts_stay_off_after_paying(aws):
    r, _ = reg(aws, plan="free")
    uid = json.loads(r["body"])["user_id"]
    aws["common"].users_table().update_item(Key={"user_id": uid}, UpdateExpression="SET #s = :s",
                                            ExpressionAttributeNames={"#s": "status"}, ExpressionAttributeValues={":s": "unsubscribed"})
    aws["plans"].grant("asha@example.com", "basic", "pay_u", 5100, "test")
    assert aws["common"].users_table().get_item(Key={"user_id": uid})["Item"]["status"] == "unsubscribed"


def test_every_revealed_chart_is_saved_and_only_the_first_is_emailed_on_free(aws):
    r, tok = reg(aws, plan="free")
    first = json.loads(r["body"])
    assert first["saved"] is True and first["email_sent"] is True
    n = len(aws["sent"])
    other = {**{k: v for k, v in BIRTH.items() if k != "email"}, "name": "Mum", "date": "1965-04-02"}
    r = aws["register"].handler(api_event(other, token=tok), None)
    out = json.loads(r["body"])
    assert r["statusCode"] == 201 and out["saved"] is True and out["email_sent"] is False and len(aws["sent"]) == n
    assert out["natal"]["lagna"] and out["status"] == "paused"
    me = json.loads(aws["account"].handler(api_event(method="GET", path="/api/me", token=tok), None)["body"])
    assert len(me["charts"]) == 2


def test_paid_accounts_get_the_dossier_for_each_new_chart(aws):
    r, tok = reg(aws, plan="basic")
    n = len(aws["sent"])
    other = {**{k: v for k, v in BIRTH.items() if k != "email"}, "name": "Dad", "date": "1962-11-20"}
    out = json.loads(aws["register"].handler(api_event(other, token=tok), None)["body"])
    assert out["saved"] is True and out["status"] == "active" and out["email_sent"] is True and len(aws["sent"]) == n + 1


def test_a_full_account_still_shows_the_chart(aws, monkeypatch):
    monkeypatch.setattr(aws["register"], "MAX_CHARTS_PER_EMAIL", 1)
    r, tok = reg(aws, plan="free")
    other = {**{k: v for k, v in BIRTH.items() if k != "email"}, "date": "1971-07-07"}
    r = aws["register"].handler(api_event(other, token=tok), None)
    out = json.loads(r["body"])
    assert r["statusCode"] == 200 and out["saved"] is False and out["natal"]["lagna"] and "not saved" in out["message"]
    assert len(aws["common"].users_table().scan()["Items"]) == 1


def test_welcome_email_limit_never_blocks_saving(aws, monkeypatch):
    monkeypatch.setattr(aws["register"], "WELCOME_EMAILS_PER_HOUR", 0)
    r, _ = reg(aws, plan="basic")
    out = json.loads(r["body"])
    assert r["statusCode"] == 201 and out["saved"] is True and out["email_sent"] is False
    assert len(aws["common"].users_table().scan()["Items"]) == 1


def test_switching_alerts_off_is_respected_when_paying_later(aws):
    r, tok = reg(aws, plan="basic")
    uid = json.loads(r["body"])["user_id"]
    p = f"/api/me/charts/{uid}"
    assert aws["account"].handler(api_event({"status": "paused"}, method="PATCH", path=p, token=tok), None)["statusCode"] == 200
    aws["plans"].grant("asha@example.com", "premium", "pay_up", 15100, "test")  # upgrading must not undo the opt-out
    assert aws["common"].users_table().get_item(Key={"user_id": uid})["Item"]["status"] == "paused"
    assert aws["account"].handler(api_event({"status": "active"}, method="PATCH", path=p, token=tok), None)["statusCode"] == 200
    item = aws["common"].users_table().get_item(Key={"user_id": uid})["Item"]
    assert item["status"] == "active" and item["alerts_opt_out"] is False


def test_free_access_with_an_end_date_and_reason(aws):
    from datetime import timedelta
    admin_tok = login(aws, "boss@example.com")["token"]
    ev = lambda body: api_event(body, path="/api/admin/access", token=admin_tok)
    assert aws["admin"].handler(ev({"emails": ["pal@example.com"], "free": True, "days": "abc"}), None)["statusCode"] == 400
    r = aws["admin"].handler(ev({"emails": ["pal@example.com"], "free": True, "days": 30, "reason": "beta tester"}), None)
    assert r["statusCode"] == 200
    plan = aws["plans"].get_plan("pal@example.com")
    assert plan["comp"] and plan["comp_until"]
    people = {p["email"]: p for p in _admin_get(aws, "/api/admin/access")["people"]}
    assert people["pal@example.com"]["state"] == "comp" and people["pal@example.com"]["comp_reason"] == "beta tester"
    audit = _admin_get(aws, "/api/admin/audit")["audit"]
    gift = next(a for a in audit if a["kind"] == "free_access_on")
    assert gift["details"]["reason"] == "beta tester" and gift["details"]["until"]
    # once the end date passes, the gift stops on its own (and it never touched billing)
    aws["common"].alerts_table().update_item(Key={"pk": "plan#pal@example.com", "sk": "plan"}, UpdateExpression="SET comp_until = :u",
                                             ExpressionAttributeValues={":u": (aws["common"].now_utc() - timedelta(days=1)).isoformat()})
    assert aws["plans"].get_plan("pal@example.com")["level"] == "free"
    assert not aws["common"].alerts_table().scan(FilterExpression=boto3.dynamodb.conditions.Attr("pk").begins_with("payment#"))["Items"]


def test_admin_sees_payments_and_plan_state(aws):
    aws["plans"].grant("payer@example.com", "premium", "pay_abc", 15100, "webhook")
    aws["plans"].grant("plus@example.com", "basic", "pay_def", 5100, "checkout")
    aws["common"].alerts_table().put_item(Item={"pk": "plan#ended@example.com", "sk": "plan", "basic": True,
                                                "premium_until": "2020-01-01T00:00:00+00:00"})
    people = {p["email"]: p for p in _admin_get(aws, "/api/admin/access")["people"]}
    assert people["payer@example.com"]["state"] == "pro" and people["payer@example.com"]["last_payment"]["id"] == "pay_abc"
    assert people["payer@example.com"]["last_payment"]["via"] == "webhook" and people["payer@example.com"]["payments"] == 1
    assert people["plus@example.com"]["state"] == "plus"
    assert people["ended@example.com"]["state"] == "pro_ended" and people["ended@example.com"]["level"] == "basic"


def test_admin_chart_preview_is_read_only_and_audited(aws):
    r, _ = reg(aws, plan="free")
    uid = json.loads(r["body"])["user_id"]
    before = aws["common"].users_table().get_item(Key={"user_id": uid})["Item"]
    out = _admin_get(aws, f"/api/admin/charts/{uid}")
    assert out["read_only"] and out["owner"] == "asha@example.com" and out["natal"]["lagna"] and out["plan"] == "premium"
    assert aws["common"].users_table().get_item(Key={"user_id": uid})["Item"] == before
    audit = _admin_get(aws, "/api/admin/audit")["audit"]
    assert any(a["kind"] == "admin_viewed_chart" and a.get("user_id") == uid for a in audit)
    user_tok = login(aws, "asha@example.com")["token"]
    assert aws["admin"].handler(api_event(method="GET", path=f"/api/admin/charts/{uid}", token=user_tok), None)["statusCode"] == 403


def test_charts_are_private_to_their_owner(aws):
    r, _ = reg(aws, email="a@example.com", plan="free")
    uid = json.loads(r["body"])["user_id"]
    other = login(aws, "b@example.com")["token"]
    for method in ("GET", "PATCH", "DELETE"):
        r = aws["account"].handler(api_event({"name": "x"} if method == "PATCH" else None, method=method,
                                             path=f"/api/me/charts/{uid}", token=other), None)
        assert r["statusCode"] == 404
    me = json.loads(aws["account"].handler(api_event(method="GET", path="/api/me", token=other), None)["body"])
    assert me["charts"] == []


def test_payment_check_against_razorpay(aws, monkeypatch):
    """AP-01: every captured payment is applied once, missed ones are applied by the check with the webhook's rules,
    refunds, failures and uncaptured payments are shown, and the result is kept as the last check."""
    pay, plans = aws["pay"], aws["plans"]
    monkeypatch.setattr(pay, "KEY_ID", "rzp_test_x")
    monkeypatch.setattr(pay, "KEY_SECRET", "sek")
    plans.grant("asha@example.com", "premium", "pay_ok", 15100, "webhook")
    plans.grant("carol@example.com", "premium", "pay_ref", 15100, "checkout")
    orders = {
        "order_ok": {"id": "order_ok", "status": "paid", "amount_paid": 15100, "notes": {"email": "asha@example.com", "plan": "premium"}},
        "order_m": {"id": "order_m", "status": "paid", "amount_paid": 15100, "notes": {"email": "Bob@Example.com", "plan": "premium"}},
        "order_x": {"id": "order_x", "status": "attempted", "amount_paid": 0, "notes": {"email": "x@example.com", "plan": "basic"}},
    }
    real = [
        {"id": "pay_ok", "order_id": "order_ok", "status": "captured", "amount": 15100, "created_at": 1765700000},
        {"id": "pay_missed", "order_id": "order_m", "status": "captured", "amount": 15100, "created_at": 1765700100},
        {"id": "pay_x", "order_id": "order_x", "status": "captured", "amount": 5100, "created_at": 1765700200},
        {"id": "pay_ref", "order_id": "order_r", "status": "refunded", "amount": 15100, "amount_refunded": 15100, "created_at": 1765700300},
        {"id": "pay_fail", "order_id": "order_f", "status": "failed", "amount": 15100, "error_description": "Bank declined", "created_at": 1765700400},
        {"id": "pay_auth", "order_id": "order_a", "status": "authorized", "amount": 5100, "created_at": 1765700500},
    ]
    abandoned = [{"id": f"pay_c{i}", "order_id": f"order_c{i}", "status": "created", "amount": 5100} for i in range(100)]
    calls = []

    def fake(method, path, body=None):
        calls.append(path)
        if path.startswith("/payments?"):
            return {"items": abandoned if "skip=0" in path else real if "skip=100" in path else []}
        return orders[path.split("/")[-1]]
    monkeypatch.setattr(pay, "_rzp", fake)

    user = login(aws, "asha@example.com")["token"]
    boss = login(aws, "boss@example.com")["token"]
    get = lambda tok: pay.handler(api_event(method="GET", path="/api/pay/reconcile", token=tok), None)
    run = lambda tok: pay.handler(api_event({}, path="/api/pay/reconcile", token=tok), None)
    assert get(user)["statusCode"] == 403 and run(user)["statusCode"] == 403
    assert json.loads(get(boss)["body"])["last"] is None

    r = run(boss)
    assert r["statusCode"] == 200, r["body"]
    s = json.loads(r["body"])["last"]
    assert s["checked"] == 106 and s["ok"] == 1  # both pages were read
    assert [a["payment_id"] for a in s["applied_now"]] == ["pay_missed"] and s["applied_now"][0]["email"] == "bob@example.com"
    assert [a["payment_id"] for a in s["not_applied"]] == ["pay_x"]
    assert s["refunded"][0]["payment_id"] == "pay_ref" and s["refunded"][0]["applied"] is True
    assert s["failed_count"] == 1 and s["failed"][0]["reason"] == "Bank declined"
    assert [u["payment_id"] for u in s["uncaptured"]] == ["pay_auth"]
    # the missed payment now counts, through the same rules as the webhook; the unpaid order granted nothing
    bob = plans.get_plan("bob@example.com")
    assert bob["level"] == "premium"
    assert plans.get_plan("x@example.com")["level"] == "free"
    # a refund is recorded and shown, but access is not taken away automatically
    rec = aws["common"].alerts_table().get_item(Key={"pk": "payment#pay_ref", "sk": "payment"})["Item"]
    assert rec["refunded_at"] and int(rec["amount_refunded"]) == 15100
    assert plans.get_plan("carol@example.com")["level"] == "premium"
    people = {p["email"]: p for p in _admin_get(aws, "/api/admin/subscribers")["people"]}
    assert people["carol@example.com"]["last_payment"]["refunded"] is True
    assert people["bob@example.com"]["last_payment"]["via"] == "reconcile"

    # a second check changes nothing: no double month, no second refund entry
    r2 = json.loads(run(boss)["body"])["last"]
    assert r2["applied_now"] == [] and r2["ok"] == 2
    assert plans.get_plan("bob@example.com")["premium_until"] == bob["premium_until"]
    audit = aws["activity"].logs_table().scan()["Items"]
    assert sum(1 for a in audit if a.get("kind") == "payment_refunded") == 1
    assert sum(1 for a in audit if a.get("kind") == "payments_checked") == 2
    last = json.loads(get(boss)["body"])
    assert last["last"]["at"] == r2["at"] and last["configured"] is True

    # the daily schedule runs the same check, and does nothing when payments are not configured
    out = pay.handler({"reconcile": True}, None)
    assert out["checked"] == 106 and out["applied_now"] == 0
    monkeypatch.setattr(pay, "KEY_SECRET", "")
    assert pay.handler({"reconcile": True}, None) == {"skipped": "payments are not configured"}
    assert run(boss)["statusCode"] == 503


def test_webhooks_out_of_order_or_repeated_grant_once(aws, monkeypatch):
    """AP-01: payment.captured before the order is paid grants nothing; order.paid grants once; a repeated webhook and
    the browser's own verify afterwards don't add a second month."""
    pay = aws["pay"]
    monkeypatch.setattr(pay, "KEY_ID", "rzp_test_x")
    monkeypatch.setattr(pay, "KEY_SECRET", "sek")
    monkeypatch.setattr(pay, "WEBHOOK_SECRET", "whsek")
    order = {"id": "order_9", "amount": 15100, "status": "attempted", "amount_paid": 0,
             "notes": {"email": "dev@example.com", "plan": "premium"}}
    monkeypatch.setattr(pay, "_rzp", lambda method, path, body=None: dict(order))

    def hook(event, with_order):
        body = json.dumps({"event": event, "payload": {"payment": {"entity": {"id": "pay_9", "order_id": "order_9"}},
                                                       **({"order": {"entity": dict(order)}} if with_order else {})}})
        ev = {**api_event(path="/api/pay/webhook", raw=body), "headers": {"X-Razorpay-Signature": _sig("whsek", body)}}
        return pay.handler(ev, None)["statusCode"]

    assert hook("payment.captured", False) == 200
    assert aws["plans"].get_plan("dev@example.com")["level"] == "free"
    order.update(status="paid", amount_paid=15100)
    assert hook("order.paid", True) == 200
    first = aws["plans"].get_plan("dev@example.com")["premium_until"]
    assert first
    assert hook("payment.captured", False) == 200 and hook("order.paid", True) == 200
    tok = login(aws, "dev@example.com")["token"]
    good = {"razorpay_order_id": "order_9", "razorpay_payment_id": "pay_9", "razorpay_signature": _sig("sek", "order_9|pay_9")}
    assert pay.handler(api_event(good, path="/api/pay/verify", token=tok), None)["statusCode"] == 200
    assert aws["plans"].get_plan("dev@example.com")["premium_until"] == first
    applied = [i for i in aws["common"].alerts_table().scan()["Items"] if i["pk"] == "payment#pay_9"]
    assert len(applied) == 1


def test_free_access_goes_by_email_not_name(aws):
    """AP-02: two people with the same name stay separate; an email typed with capitals or spaces finds the right one."""
    reg(aws, "ravi.one@example.com", plan="free", name="Ravi Shah")
    reg(aws, "ravi.two@example.com", plan="free", name="Ravi Shah")
    boss = login(aws, "boss@example.com")["token"]
    r = aws["admin"].handler(api_event({"emails": ["  Ravi.One@Example.COM "], "free": True, "reason": "family"},
                                       path="/api/admin/access", token=boss), None)
    assert r["statusCode"] == 200, r["body"]
    plans = aws["plans"]
    assert plans.get_plan("ravi.one@example.com")["comp"] is True
    assert plans.get_plan(" RAVI.ONE@example.com ")["comp"] is True
    assert plans.get_plan("ravi.two@example.com")["level"] == "free"
    people = [p for p in _admin_get(aws, "/api/admin/access")["people"] if p.get("name") == "Ravi Shah"]
    assert sorted(p["email"] for p in people) == ["ravi.one@example.com", "ravi.two@example.com"]
    assert {p["email"]: p["comp"] for p in people} == {"ravi.one@example.com": True, "ravi.two@example.com": False}


def test_chart_context_is_optional_validated_and_private(aws):
    """AP-10: quick answers about the person are stored with their chart, from fixed choices only, and never change the
    calculation."""
    r, tok = reg(aws, plan="free")
    uid = json.loads(r["body"])["user_id"]
    p = f"/api/me/charts/{uid}"
    users = aws["common"].users_table()
    natal_before = users.get_item(Key={"user_id": uid})["Item"]["natal_json"]

    ctx = {"relationship": "married", "work": "business", "familiarity": "new", "interests": ["money", "career", "money"]}
    r = aws["account"].handler(api_event({"context": ctx}, method="PATCH", path=p, token=tok), None)
    assert r["statusCode"] == 200, r["body"]
    saved = json.loads(r["body"])["chart"]["context"]
    assert saved == {"relationship": "married", "work": "business", "familiarity": "new", "interests": ["career", "money"]}
    assert users.get_item(Key={"user_id": uid})["Item"]["natal_json"] == natal_before  # the chart itself is untouched

    r = aws["account"].handler(api_event(method="GET", path=p, token=tok), None)
    assert json.loads(r["body"])["chart"]["context"]["work"] == "business"

    # skipped questions are simply absent; anything outside the choices is refused
    r = aws["account"].handler(api_event({"context": {"work": "studying", "relationship": ""}}, method="PATCH", path=p, token=tok), None)
    assert json.loads(r["body"])["chart"]["context"] == {"work": "studying"}
    for bad in ({"relationship": "complicated"}, {"income": "high"}, {"interests": ["gambling"]}, {"interests": "career"}, "x"):
        r = aws["account"].handler(api_event({"context": bad}, method="PATCH", path=p, token=tok), None)
        assert r["statusCode"] == 400, bad

    # someone else can't read or change it
    other = login(aws, "ravi@example.com")["token"]
    r = aws["account"].handler(api_event({"context": {"work": "retired"}}, method="PATCH", path=p, token=other), None)
    assert r["statusCode"] == 404

    # clearing removes it
    r = aws["account"].handler(api_event({"context": None}, method="PATCH", path=p, token=tok), None)
    assert "context" not in json.loads(r["body"])["chart"]
