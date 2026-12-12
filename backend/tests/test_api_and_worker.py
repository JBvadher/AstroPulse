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
