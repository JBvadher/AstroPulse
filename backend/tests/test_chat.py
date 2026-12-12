"""Ask Astro Pulse end to end: API -> worker -> engine -> (mocked) model -> checked answer."""
import base64
import importlib
import json
import re
import struct
import zlib

import httpx2
import pytest
from anthropic import Anthropic, AnthropicBedrock, DefaultHttpxClient

from test_api_and_worker import BIRTH, api_event, aws, login, reg  # noqa: F401  (aws is a fixture)


def _events(text: str, stop: str = "end_turn", model: str = "claude-opus-5-5") -> list[dict]:
    return [
        {"type": "message_start", "message": {"id": "m", "type": "message", "role": "assistant", "model": model,
                                              "content": [], "stop_reason": None, "stop_sequence": None,
                                              "usage": {"input_tokens": 9000, "output_tokens": 1}}},
        {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}},
        {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": text}},
        {"type": "content_block_stop", "index": 0},
        {"type": "message_delta", "delta": {"stop_reason": stop, "stop_sequence": None}, "usage": {"output_tokens": 3000}},
        {"type": "message_stop"},
    ]


def _sse(text: str, stop: str = "end_turn") -> bytes:
    return "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in _events(text, stop)).encode()


def _aws_frame(payload: dict) -> bytes:
    """One AWS event-stream message, the framing Bedrock's invoke-with-response-stream uses."""
    headers = b""
    for name, value in ((":event-type", "chunk"), (":content-type", "application/json"), (":message-type", "event")):
        n, v = name.encode(), value.encode()
        headers += struct.pack(">B", len(n)) + n + struct.pack(">BH", 7, len(v)) + v
    body = json.dumps(payload).encode()
    prelude = struct.pack(">II", 12 + len(headers) + len(body) + 4, len(headers))
    msg = prelude + struct.pack(">I", zlib.crc32(prelude)) + headers + body
    return msg + struct.pack(">I", zlib.crc32(msg))


def _bedrock(text: str, stop: str = "end_turn") -> bytes:
    return b"".join(_aws_frame({"bytes": base64.b64encode(json.dumps(e).encode()).decode()}) for e in _events(text, stop))


LEAN_FOR = {"Strongly favourable": "yes", "Favourable": "likely_yes", "Mixed": "too_close", "Unfavourable": "likely_no",
            "Strongly unfavourable": "no"}


class FakeModel:
    """Answers the plan call and the answer call; the answer cites ids found in the dossier.

    Works for the Anthropic API (SSE) and for Bedrock (AWS event stream, model in the URL)."""

    def __init__(self, clarify=False, bad_ids=False, refuse=False, questions=1, deny_models=()):
        self.clarify, self.bad_ids, self.refuse, self.questions = clarify, bad_ids, refuse, questions
        self.deny_models = set(deny_models)
        self.requests = []

    def __call__(self, request):
        body = json.loads(request.content)
        bedrock = "/model/" in request.url.path
        if bedrock:
            body["model"] = request.url.path.split("/model/")[1].split("/")[0]
            body["_url"] = request.url.path
        self.requests.append(body)
        if body["model"] in self.deny_models:
            return httpx2.Response(403, headers={"x-amzn-ErrorType": "AccessDeniedException"},
                                   json={"message": "You don't have access to the model with the specified model ID."})

        def reply(text, stop="end_turn"):
            if bedrock:
                return httpx2.Response(200, headers={"content-type": "application/vnd.amazon.eventstream"},
                                       content=_bedrock(text, stop))
            return httpx2.Response(200, headers={"content-type": "text/event-stream"}, content=_sse(text, stop))

        system = body["system"][0]["text"]
        if "You route questions" in system:
            qs = [{"question": "Will I pass my exam on 20 December?", "topic": "exam", "target_date": "2026-12-20",
                   "target_time": "", "time_frame_end": ""},
                  {"question": "When will I get married?", "topic": "marriage", "target_date": "", "target_time": "",
                   "time_frame_end": ""},
                  {"question": "Will I get a job in the next six months?", "topic": "job", "target_date": "",
                   "target_time": "", "time_frame_end": "2027-06-12"},
                  {"question": "Will I buy a house?", "topic": "property", "target_date": "", "target_time": "",
                   "time_frame_end": ""}][:self.questions]
            plan = {"questions": qs, "horary_number": 0, "about_someone_else": False,
                    "needs_clarification": self.clarify,
                    "clarification": "Which exam and on what date?" if self.clarify else "", "context": ""}
            return reply(json.dumps(plan))
        if self.refuse:
            return reply("", stop="refusal")
        dossier = body["messages"][0]["content"]
        label = dossier.split("== CONSENSUS: ")[1].split(" (")[0]
        ids = [line[1:line.index("]")] for line in dossier.splitlines() if line.startswith("[")]
        k = next(i for i in ids if i.startswith("K"))
        d = next(i for i in ids if i.startswith("D"))
        ans = {"lean": LEAN_FOR[label], "verdict": label, "confidence": "medium",
               "headline": "Yes, the chart supports passing with steady effort.",
               "summary": "Your chart promises success in studies and the current period helps.", "timing": [],
               "advice": ["Revise early in the day."], "remedies": [],
               "caveats": ["Astrology shows tendencies, not certainties."],
               "reasons_for": [{"point": "The planet that decides exams in the KP method points to success.",
                                "evidence": ["X42" if self.bad_ids else k]}],
               "reasons_against": [{"point": "Your main planetary period also touches delays.", "evidence": [d]}]}
        return reply(json.dumps(ans))


@pytest.fixture
def chat(aws, monkeypatch):  # noqa: F811
    monkeypatch.setenv("CHAT_WORKER_FUNCTION", "test-chat-worker")
    monkeypatch.setenv("CHAT_MONTHLY_LIMIT", "2")
    from handlers import chat as chat_mod
    from handlers import chat_worker
    importlib.reload(chat_mod)
    importlib.reload(chat_worker)
    invoked = []

    class FakeLambda:
        def invoke(self, **kw):
            invoked.append(json.loads(kw["Payload"]))
            return {"StatusCode": 202}

    monkeypatch.setattr(chat_mod.boto3, "client", lambda name, **kw: FakeLambda())
    model = FakeModel()
    from engine import oracle
    monkeypatch.setenv("CHAT_PROVIDER", "anthropic")

    def client():
        transport = httpx2.MockTransport(model)
        if oracle.provider() == "bedrock":
            return AnthropicBedrock(aws_region="ap-south-1", aws_access_key="test", aws_secret_key="test",
                                    http_client=httpx2.Client(transport=transport), max_retries=0)
        return Anthropic(api_key="test", http_client=DefaultHttpxClient(transport=transport))
    monkeypatch.setattr(oracle, "_client", client)
    return {**aws, "api": chat_mod, "cworker": chat_worker, "invoked": invoked, "model": model}


def _ask(chat, tok, **body):
    r = chat["api"].handler(api_event({"question": "I have an exam on 20 December, will I pass?", **body},
                                      path="/api/chat/ask", token=tok), None)
    return r["statusCode"], json.loads(r["body"])


def _job(chat, tok, job_id):
    r = chat["api"].handler(api_event(method="GET", path=f"/api/chat/job/{job_id}", token=tok), None)
    return json.loads(r["body"])


def test_pro_user_gets_a_cited_answer(chat):
    r, tok = reg(chat, email="pro@example.com", plan="premium")
    chart_id = json.loads(r["body"])["user_id"]
    status, body = _ask(chat, tok, chart_id=chart_id)
    assert status == 202 and body["used"] == 1 and body["limit"] == 2
    job_id = chat["invoked"][0]["job_id"]
    assert _job(chat, tok, job_id)["status"] == "queued"
    chat["cworker"].handler({"job_id": job_id}, None)
    out = _job(chat, tok, job_id)
    assert out["status"] == "done", out
    a = out["answer"]
    assert a["type"] == "answer" and a["headline"] and not a.get("engine_only")
    assert a["verdict"] == out["summary"]["consensus"]["label"]
    for r_ in a["reasons_for"] + a["reasons_against"]:
        assert all(i in out["summary"]["evidence"] for i in r_["evidence"])
    # the answer request used the dossier, fallbacks and high effort
    req = chat["model"].requests[-1]
    assert req["fallbacks"] == "default" and req["output_config"]["effort"] == "high"
    assert "DOSSIER" in req["messages"][0]["content"]
    hist = json.loads(chat["api"].handler(api_event(method="GET", path="/api/chat/history", token=tok), None)["body"])
    assert hist["items"][0]["question"].startswith("I have an exam") and hist["used"] == 1
    # someone else cannot read the job
    other = login(chat, "nosy@example.com")["token"]
    assert chat["api"].handler(api_event(method="GET", path=f"/api/chat/job/{job_id}", token=other), None)["statusCode"] == 404


def test_free_and_plus_users_cannot_ask(chat):
    _, tok = reg(chat, email="plus@example.com", plan="basic")
    status, body = _ask(chat, tok, birth={k: v for k, v in BIRTH.items() if k != "email"})
    assert status == 402 and body["plan_required"] == "premium"


def test_monthly_limit_and_refunds(chat):
    r, tok = reg(chat, email="pro2@example.com", plan="premium")
    cid = json.loads(r["body"])["user_id"]
    chat["model"].clarify = True
    s, _ = _ask(chat, tok, chart_id=cid)
    chat["cworker"].handler(chat["invoked"][-1], None)
    out = _job(chat, tok, chat["invoked"][-1]["job_id"])
    assert out["answer"]["type"] == "clarify" and "date" in out["answer"]["headline"]
    chat["model"].clarify = False
    assert _ask(chat, tok, chart_id=cid)[0] == 202       # the clarification was refunded: 1 used
    assert _ask(chat, tok, chart_id=cid)[0] == 202       # 2 used
    s, body = _ask(chat, tok, chart_id=cid)
    assert s == 429 and body["limit"] == 2


def test_admin_is_unlimited_and_bad_citations_fall_back(chat):
    tok = login(chat, "boss@example.com")["token"]
    birth = {k: v for k, v in BIRTH.items() if k != "email"}
    chat["model"].bad_ids = True
    for _ in range(3):
        assert _ask(chat, tok, birth=birth)[0] == 202
    chat["cworker"].handler(chat["invoked"][-1], None)
    a = _job(chat, tok, chat["invoked"][-1]["job_id"])["answer"]
    assert a["engine_only"] is True            # invented ids twice -> engine-only answer, never an unverified one


def test_refusal_is_not_counted(chat):
    r, tok = reg(chat, email="pro3@example.com", plan="premium")
    cid = json.loads(r["body"])["user_id"]
    chat["model"].refuse = True
    _ask(chat, tok, chart_id=cid)
    chat["cworker"].handler(chat["invoked"][-1], None)
    a = _job(chat, tok, chat["invoked"][-1]["job_id"])["answer"]
    assert a["type"] == "declined"
    assert chat["api"].usage("pro3@example.com") == 0


def test_validation(chat):
    r, tok = reg(chat, email="pro4@example.com", plan="premium")
    cid = json.loads(r["body"])["user_id"]
    assert _ask(chat, tok, chart_id=cid, question="hi")[0] == 400
    assert _ask(chat, tok, chart_id=cid, horary_number=300)[0] == 400
    assert _ask(chat, tok, chart_id="nope")[0] == 404


# ---------------------------------------------------------------- paid deep answers (₹99, most capable model)

def _fake_razorpay(chat, monkeypatch):
    pay = chat["pay"]
    monkeypatch.setattr(pay, "KEY_ID", "rzp_test_x")
    monkeypatch.setattr(pay, "KEY_SECRET", "sek")
    orders = {}

    def fake(method, path, body=None):
        if method == "POST":
            oid = f"order_{len(orders) + 1}"
            orders[oid] = {"id": oid, "amount": body["amount"], "notes": body["notes"], "status": "created", "amount_paid": 0}
            return orders[oid]
        return orders[path.split("/")[-1]]
    monkeypatch.setattr(pay, "_rzp", fake)
    return pay, orders


def _paid_verify(pay, orders, oid, pid, tok):
    import hashlib
    import hmac
    orders[oid].update(status="paid", amount_paid=orders[oid]["amount"])
    sig = hmac.new(b"sek", f"{oid}|{pid}".encode(), hashlib.sha256).hexdigest()
    r = pay.handler(api_event({"razorpay_order_id": oid, "razorpay_payment_id": pid, "razorpay_signature": sig},
                              path="/api/pay/verify", token=tok), None)
    return json.loads(r["body"])


def test_deep_answer_is_paid_per_answer_and_uses_the_deepest_model(chat, monkeypatch):
    r, tok = reg(chat, email="deep@example.com", plan="premium")
    cid = json.loads(r["body"])["user_id"]
    status, body = _ask(chat, tok, chart_id=cid, mode="deep")
    assert status == 402 and body["deep_required"] and body["price"] == 9900

    pay, orders = _fake_razorpay(chat, monkeypatch)
    o = json.loads(pay.handler(api_event({"plan": "deep"}, path="/api/pay/order", token=tok), None)["body"])
    assert o["amount"] == 9900
    plan = _paid_verify(pay, orders, o["order_id"], "pay_deep_1", tok)
    assert plan["deep_credits"] == 1 and plan["level"] == "premium" and plan["prices"]["deep"] == 9900

    status, body = _ask(chat, tok, chart_id=cid, mode="deep")
    assert status == 202 and body["mode"] == "deep" and body["deep_credits"] == 0
    assert body["used"] == 0                       # the monthly allowance is untouched
    job_id = chat["invoked"][-1]["job_id"]
    chat["cworker"].handler({"job_id": job_id}, None)
    out = _job(chat, tok, job_id)
    assert out["status"] == "done" and out["mode"] == "deep" and not out["answer"].get("engine_only")
    reqs = chat["model"].requests
    assert reqs[0]["model"] == "claude-opus-5-5" and reqs[0]["output_config"]["effort"] == "low"  # routing is light
    assert {r["model"] for r in reqs[1:]} == {"claude-fable-5-2"}      # the answer used the deepest model
    assert reqs[-1]["max_tokens"] == 32000
    hist = json.loads(chat["api"].handler(api_event(method="GET", path="/api/chat/history", token=tok), None)["body"])
    assert hist["items"][0]["mode"] == "deep" and hist["deep_credits"] == 0
    assert _ask(chat, tok, chart_id=cid, mode="deep")[0] == 402   # one payment, one answer


def test_deep_credit_comes_back_when_we_cannot_deliver(chat):
    r, tok = reg(chat, email="deep2@example.com", plan="premium")
    cid = json.loads(r["body"])["user_id"]
    plans = chat["plans"]
    plans.grant("deep2@example.com", "deep", "pay_d2", 9900, "test")
    chat["model"].refuse = True
    assert _ask(chat, tok, chart_id=cid, mode="deep")[0] == 202
    assert plans.get_plan("deep2@example.com")["deep_credits"] == 0
    chat["cworker"].handler(chat["invoked"][-1], None)
    assert plans.get_plan("deep2@example.com")["deep_credits"] == 1      # refusal: credit returned
    chat["model"].refuse, chat["model"].bad_ids = False, True
    assert _ask(chat, tok, chart_id=cid, mode="deep")[0] == 202
    chat["cworker"].handler(chat["invoked"][-1], None)
    a = _job(chat, tok, chat["invoked"][-1]["job_id"])["answer"]
    assert a["engine_only"] and a["not_counted"]
    assert plans.get_plan("deep2@example.com")["deep_credits"] == 1      # engine-only reading: credit returned


def test_standard_answer_that_falls_back_is_not_counted(chat):
    r, tok = reg(chat, email="pro5@example.com", plan="premium")
    cid = json.loads(r["body"])["user_id"]
    chat["model"].bad_ids = True
    assert _ask(chat, tok, chart_id=cid)[0] == 202
    assert chat["api"].usage("pro5@example.com") == 1
    chat["cworker"].handler(chat["invoked"][-1], None)
    assert chat["api"].usage("pro5@example.com") == 0
    assert {req["model"] for req in chat["model"].requests} == {"claude-opus-5-5"}


def test_only_pro_buys_deep_answers_and_admins_ask_free(chat, monkeypatch):
    pay, _ = _fake_razorpay(chat, monkeypatch)
    _, tok = reg(chat, email="plus2@example.com", plan="basic")
    assert pay.handler(api_event({"plan": "deep"}, path="/api/pay/order", token=tok), None)["statusCode"] == 402
    boss = login(chat, "boss@example.com")["token"]
    birth = {k: v for k, v in BIRTH.items() if k != "email"}
    status, body = _ask(chat, boss, birth=birth, mode="deep")
    assert status == 202 and body["mode"] == "deep"


def test_asking_place_without_timezone_is_resolved(chat):
    r, tok = reg(chat, email="pro6@example.com", plan="premium")
    cid = json.loads(r["body"])["user_id"]
    assert _ask(chat, tok, chart_id=cid, place={"latitude": 23.0225, "longitude": 72.5714, "name": "Ahmedabad"})[0] == 202
    job = chat["common"].alerts_table().get_item(Key={"pk": f"chatjob#{chat['invoked'][-1]['job_id']}", "sk": "job"})["Item"]
    assert json.loads(job["place"])["timezone"] == "Asia/Kolkata"


# ---------------------------------------------------------------- Round 6: Bedrock, plain answers, several questions

def test_bedrock_runs_claude_in_the_aws_account(chat, monkeypatch):
    monkeypatch.setenv("CHAT_PROVIDER", "bedrock")
    r, tok = reg(chat, email="bed@example.com", plan="premium")
    cid = json.loads(r["body"])["user_id"]
    assert _ask(chat, tok, chart_id=cid)[0] == 202
    chat["cworker"].handler(chat["invoked"][-1], None)
    out = _job(chat, tok, chat["invoked"][-1]["job_id"])
    a = out["answer"]
    assert a["type"] == "answer" and not a.get("engine_only") and a["lean"] in ("yes", "likely_yes", "too_close",
                                                                               "likely_no", "no")
    reqs = chat["model"].requests
    assert all(r_["_url"].startswith("/model/global.anthropic.claude-opus-5-5/invoke-with-response-stream") for r_ in reqs)
    assert all("fallbacks" not in r_ and "anthropic_beta" not in r_ for r_ in reqs)   # Bedrock has no server fallbacks
    assert reqs[-1]["output_config"]["format"]["type"] == "json_schema"
    assert chat["api"].usage("bed@example.com") == 1


def test_deep_answer_uses_opus_at_max_effort_when_fable_is_not_enabled(chat, monkeypatch):
    monkeypatch.setenv("CHAT_PROVIDER", "bedrock")
    chat["model"].deny_models = {"global.anthropic.claude-fable-5-2"}
    r, tok = reg(chat, email="deep3@example.com", plan="premium")
    cid = json.loads(r["body"])["user_id"]
    chat["plans"].grant("deep3@example.com", "deep", "pay_d3", 9900, "test")
    assert _ask(chat, tok, chart_id=cid, mode="deep")[0] == 202
    chat["cworker"].handler(chat["invoked"][-1], None)
    a = _job(chat, tok, chat["invoked"][-1]["job_id"])["answer"]
    assert a["type"] == "answer" and not a.get("engine_only")
    last = chat["model"].requests[-1]
    assert last["model"] == "global.anthropic.claude-opus-5-5" and last["output_config"]["effort"] == "max"
    assert chat["plans"].get_plan("deep3@example.com")["deep_credits"] == 0       # delivered, so the credit is spent
    job = chat["common"].alerts_table().get_item(Key={"pk": f"chatjob#{chat['invoked'][-1]['job_id']}", "sk": "job"})["Item"]
    assert job["model"] == "claude-opus-5-5"                                       # the 403 call cost nothing


def test_several_questions_in_one_message_count_as_one(chat):
    r, tok = reg(chat, email="multi@example.com", plan="premium")
    cid = json.loads(r["body"])["user_id"]
    chat["model"].questions = 4                      # more than three: the first three are answered
    assert _ask(chat, tok, chart_id=cid, question="Will I pass on 20 Dec, when will I marry, a job soon? A house?")[0] == 202
    chat["cworker"].handler(chat["invoked"][-1], None)
    out = _job(chat, tok, chat["invoked"][-1]["job_id"])
    a = out["answer"]
    assert a["type"] == "multi" and len(a["parts"]) == 3 and not a["not_counted"]
    assert [p["question"] for p in a["parts"]][1] == "When will I get married?"
    assert len(out["summary"]["parts"]) == 3
    job_req = [r_ for r_ in chat["model"].requests if "next six months" in r_["messages"][0]["content"]
               and "DOSSIER" in r_["messages"][0]["content"]]
    assert job_req and "USER'S TIME FRAME: from" in job_req[0]["messages"][0]["content"]
    assert chat["api"].usage("multi@example.com") == 1
    hist = json.loads(chat["api"].handler(api_event(method="GET", path="/api/chat/history", token=tok), None)["body"])
    assert hist["items"][0]["answer"]["type"] == "multi"


def test_engine_only_reading_is_plain_and_admins_see_why(chat):
    boss = login(chat, "boss@example.com")["token"]
    birth = {k: v for k, v in BIRTH.items() if k != "email"}
    chat["model"].bad_ids = True
    assert _ask(chat, boss, birth=birth)[0] == 202
    chat["cworker"].handler(chat["invoked"][-1], None)
    out = _job(chat, boss, chat["invoked"][-1]["job_id"])
    a = out["answer"]
    assert a["engine_only"] and a["not_counted"] and a["lean"]
    text = a["headline"] + " " + a["summary"]
    assert "pillar" not in text.lower() and not re.search(r"\b[NKDTPW]\d\b", text)
    assert "check failed twice" in out["admin_note"]
    # a regular user never sees the note
    r, tok = reg(chat, email="pro7@example.com", plan="premium")
    assert _ask(chat, tok, chart_id=json.loads(r["body"])["user_id"])[0] == 202
    chat["cworker"].handler(chat["invoked"][-1], None)
    assert "admin_note" not in _job(chat, tok, chat["invoked"][-1]["job_id"])


def test_check_rejects_a_lean_that_contradicts_the_verdict_and_ids_in_text():
    from engine import oracle
    analysis = {"evidence": [{"id": "K1"}, {"id": "D1"}], "timing_windows": [],
                "consensus": {"label": "Unfavourable"}}
    base = {"verdict": "Unfavourable", "confidence": "low", "headline": "Likely not for now.", "summary": "s",
            "reasons_for": [], "reasons_against": [{"point": "p", "evidence": ["K1"]}], "timing": [], "advice": [],
            "remedies": [], "caveats": []}
    ok = oracle.Answer(lean="likely_no", **base)
    assert oracle.check(ok, analysis) == []
    assert any("lean" in p for p in oracle.check(oracle.Answer(lean="yes", **base), analysis))
    leaky = oracle.Answer(lean="likely_no", **{**base, "summary": "As K1 shows, it is hard."})
    assert any("evidence ids" in p for p in oracle.check(leaky, analysis))
    chart_name = oracle.Answer(lean="likely_no", **{**base, "summary": "Your D9 and D1 charts agree."})
    assert oracle.check(chart_name, analysis) == []          # divisional chart names are not evidence ids


def test_time_frame_note_lists_windows_inside_and_after():
    from engine import oracle
    a = {"timing_windows": [{"start": "2027-03-01"}, {"start": "2027-09-01"}]}
    note = oracle.time_frame_note(a, "2027-06-12", "2026-12-12")
    assert "inside it: W1" in note and "after it: W2 from 2027-09-01" in note
    assert oracle.time_frame_note(a, "not a date", "2026-12-12") == ""


def test_admin_sees_what_each_answer_cost(chat):
    r, tok = reg(chat, email="cost@example.com", plan="premium")
    cid = json.loads(r["body"])["user_id"]
    assert _ask(chat, tok, chart_id=cid)[0] == 202
    chat["cworker"].handler(chat["invoked"][-1], None)
    boss = login(chat, "boss@example.com")["token"]
    out = json.loads(chat["admin"].handler(api_event(method="GET", path="/api/admin/chats", token=boss), None)["body"])
    row = out["chats"][0]
    assert row["email"] == "cost@example.com" and row["parts"] == 1 and row["mode"] == "standard"
    assert float(row["cost_usd"]) > 0 and row["tokens_in"] > 0 and "ttl" not in row
    t = out["totals"]
    assert t["messages"] == 1 and t["questions"] == 1 and t["usd"] == float(row["cost_usd"]) == t["usd_per_message"]
    assert t["by_mode"]["standard"]["messages"] == 1 and t["engine_only"] == 0
    assert chat["admin"].handler(api_event(method="GET", path="/api/admin/chats", token=tok), None)["statusCode"] == 403
