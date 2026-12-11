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
        import importlib

        from handlers import common
        importlib.reload(common)
        common.dynamodb.cache_clear()
        from handlers import register_chart, transit_worker, unsubscribe
        for m in (register_chart, transit_worker, unsubscribe):
            importlib.reload(m)
        sent = []
        monkeypatch.setattr(mailer, "send_email", lambda *a, **k: sent.append(a) or "msg-1")
        register_chart.send_email = mailer.send_email
        transit_worker.send_email = mailer.send_email
        yield {"register": register_chart, "worker": transit_worker, "unsub": unsubscribe, "sent": sent, "common": common}


def api_event(body=None, method="POST", qs=None, raw=None):
    return {
        "body": raw if raw is not None else (json.dumps(body) if body is not None else None),
        "queryStringParameters": qs,
        "requestContext": {"http": {"method": method, "sourceIp": "1.2.3.4"}, "domainName": "api.example.com"},
        "headers": {},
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
    monkeypatch.setattr(aws["register"], "send_email", reject)
    r = json.loads(aws["register"].handler(api_event(BIRTH), None)["body"])
    assert r["email_sent"] is False and "couldn't email" in r["message"]
