"""Ask Astro Pulse end to end: API -> worker -> engine -> (mocked) model -> checked answer."""
import importlib
import json

import httpx2
import pytest
from anthropic import Anthropic, DefaultHttpxClient

from test_api_and_worker import BIRTH, api_event, aws, login, reg  # noqa: F401  (aws is a fixture)


def _sse(text: str, stop: str = "end_turn") -> bytes:
    out = []

    def e(name, data):
        out.append(f"event: {name}\ndata: {json.dumps(data)}\n\n")

    e("message_start", {"type": "message_start", "message": {"id": "m", "type": "message", "role": "assistant",
                                                             "model": "claude-opus-5-5", "content": [], "stop_reason": None,
                                                             "stop_sequence": None, "usage": {"input_tokens": 9000, "output_tokens": 1}}})
    e("content_block_start", {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}})
    e("content_block_delta", {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": text}})
    e("content_block_stop", {"type": "content_block_stop", "index": 0})
    e("message_delta", {"type": "message_delta", "delta": {"stop_reason": stop, "stop_sequence": None},
                        "usage": {"output_tokens": 3000}})
    e("message_stop", {"type": "message_stop"})
    return "".join(out).encode()


class FakeModel:
    """Answers the plan call and the answer call; the answer cites ids found in the dossier."""

    def __init__(self, clarify=False, bad_ids=False, refuse=False):
        self.clarify, self.bad_ids, self.refuse = clarify, bad_ids, refuse
        self.requests = []

    def __call__(self, request):
        body = json.loads(request.content)
        self.requests.append(body)
        system = body["system"][0]["text"]
        if "You route questions" in system:
            plan = {"topic": "exam", "restated_question": "Will I pass?", "target_date": "2026-12-20", "target_time": "",
                    "horary_number": 0, "about_someone_else": False, "needs_clarification": self.clarify,
                    "clarification": "Which exam and on what date?" if self.clarify else "", "context": ""}
            return httpx2.Response(200, headers={"content-type": "text/event-stream"}, content=_sse(json.dumps(plan)))
        if self.refuse:
            return httpx2.Response(200, headers={"content-type": "text/event-stream"}, content=_sse("", stop="refusal"))
        dossier = body["messages"][0]["content"]
        label = dossier.split("== CONSENSUS: ")[1].split(" (")[0]
        ids = [line[1:line.index("]")] for line in dossier.splitlines() if line.startswith("[")]
        k = next(i for i in ids if i.startswith("K"))
        d = next(i for i in ids if i.startswith("D"))
        ans = {"verdict": label, "confidence": "medium", "headline": "The chart supports passing with steady effort.",
               "summary": "Four of five pillars lean your way.", "timing": [], "advice": ["Revise early in the day."],
               "remedies": [], "caveats": ["Astrology shows tendencies, not certainties."],
               "reasons_for": [{"point": "The 4th cusp sub lord signifies 4, 9 and 11.", "evidence": ["X42" if self.bad_ids else k]}],
               "reasons_against": [{"point": "The Mahadasha lord signifies denial houses.", "evidence": [d]}]}
        return httpx2.Response(200, headers={"content-type": "text/event-stream"}, content=_sse(json.dumps(ans)))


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
    monkeypatch.setattr(oracle, "_client",
                        lambda: Anthropic(api_key="test", http_client=DefaultHttpxClient(transport=httpx2.MockTransport(model))))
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
    models = {req["model"] for req in chat["model"].requests}
    assert models == {"claude-fable-5-2"}          # both the routing and the answer used the deepest model
    assert chat["model"].requests[-1]["max_tokens"] == 64000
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
