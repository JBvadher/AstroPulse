from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from engine import synthesizer
from engine.jyotish_core import build_natal_chart
from engine.transit_scanner import Sky, scan_user


@pytest.fixture(scope="module")
def setup():
    natal = build_natal_chart("1990-01-15", "10:30:00", 19.076, 72.8777, "Asia/Kolkata", name="Asha")
    start = datetime(2025, 3, 20, tzinfo=timezone.utc)
    events = [e for e in scan_user(natal, Sky(start, start + timedelta(days=15))) if e.severity >= 5]
    return natal, events


def test_deterministic_digest_has_all_sections(setup, monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "none")
    natal, events = setup
    subject, html, text, writer = synthesizer.render_digest(natal, events, "https://x/unsub")
    assert writer == "deterministic"
    assert subject.startswith("Astro Pulse: ")
    assert text.count("7. Remedial alignment") == len(events)
    assert "https://x/unsub" in html and "<script" not in html


def test_llm_failure_falls_back(setup, monkeypatch):
    natal, events = setup
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    import anthropic

    class Boom:
        def __init__(self, *a, **k):
            raise RuntimeError("network down")
    monkeypatch.setattr(anthropic, "Anthropic", Boom)
    *_, writer = synthesizer.render_digest(natal, events, "https://x/unsub")
    assert writer == "deterministic"


def test_llm_success_and_refusal(setup, monkeypatch):
    natal, events = setup
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    import anthropic
    calls = {}

    def fake_client(stop_reason):
        class C:
            def __init__(self, *a, **k):
                self.beta = SimpleNamespace(messages=SimpleNamespace(create=self.create))

            def create(self, **kw):
                calls.update(kw)
                return SimpleNamespace(stop_reason=stop_reason,
                                       content=[SimpleNamespace(type="text", text="## Deep reading\n- **bold** point")])
        return C

    monkeypatch.setattr(anthropic, "Anthropic", fake_client("end_turn"))
    _, html, _, writer = synthesizer.render_digest(natal, events, "https://x/unsub")
    assert writer == "llm" and ">bold</strong>" in html
    assert calls["model"] == "claude-opus-5-5" and '"events"' in calls["messages"][0]["content"]
    monkeypatch.setattr(anthropic, "Anthropic", fake_client("refusal"))
    *_, writer = synthesizer.render_digest(natal, events, "https://x/unsub")
    assert writer == "deterministic"


def test_markdown_escapes_html():
    out = synthesizer.markdown_to_html("## <b>x</b>\n- a & b")
    assert "&lt;b&gt;" in out and "&amp;" in out


def test_email_templates_are_well_formed():
    """Every inline style must survive attribute quoting (a stray quote silently drops the whole design)."""
    from html.parser import HTMLParser

    from engine import email_templates as T

    natal = build_natal_chart("1990-01-15", "10:30", 19.076, 72.8777, "Asia/Kolkata", name="Asha")
    events = sorted(scan_user(natal, Sky(datetime(2025, 3, 20, tzinfo=timezone.utc), datetime(2025, 4, 10, tzinfo=timezone.utc))),
                    key=lambda e: -e.severity)[:2]
    _, digest, text, _ = synthesizer.render_digest(natal, events, "https://x/unsub")
    _, code_html = T.code_email("123456", "login")

    class Styles(HTMLParser):
        bad = []

        def handle_starttag(self, tag, attrs):
            for k, v in attrs:
                if k == "style" and "font:" in (v or "") and "sans-serif" not in v:
                    self.bad.append((tag, v))
            if any(k not in ("style", "role", "cellpadding", "cellspacing", "border", "width", "height", "align", "valign",
                             "bgcolor", "href", "class", "lang", "charset", "name", "content", "colspan") for k, _ in attrs):
                self.bad.append((tag, attrs))

    for doc in (digest, code_html):
        s = Styles()
        s.feed(doc)
        assert not s.bad, s.bad[:3]
    assert "1. Event header" in text and "7. Remedial" in text and "Unsubscribe" in digest
    assert all(d in code_html for d in "123456") and "123456 is your Astro Pulse code" in code_html


def test_deep_analysis_blocks():
    from engine.deep_analysis import _tara, deep_blocks

    assert _tara(10, 4)[:2] == (22, "Kshema")      # Purva Phalguni -> Mrigashira
    assert _tara(0, 0)[1] == "Janma" and _tara(0, 6)[1] == "Naidhana"
    natal = build_natal_chart("1990-01-15", "10:30", 19.076, 72.8777, "Asia/Kolkata")
    sky = Sky(datetime(2025, 3, 20, tzinfo=timezone.utc), datetime(2025, 4, 10, tzinfo=timezone.utc))
    ingress = next(e for e in scan_user(natal, sky) if e.type == "ingress" and e.planet == "Saturn")
    blocks = {b["title"]: b["items"] for b in deep_blocks(ingress, natal)}
    moon = " ".join(blocks["Moon-based checks: Gochara, Vedha, Tara Bala"])
    assert "8th from your Moon" in moon and "Murti Nirnaya" in moon          # Pisces is 8th from a Leo Moon
    assert any("Pisces is ruled by Jupiter" in x for x in blocks["Natal promise and dispositor"])
    assert "Double transit (Jupiter + Saturn)" in blocks and "Dasha linkage" in blocks
    assert not any("th house" in x and ("3th" in x or "2th" in x) for x in blocks["Where Saturn looks from here (graha drishti)"])
