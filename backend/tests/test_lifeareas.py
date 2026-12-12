"""Deep career, money and love readings: structure, classical rules, honest windows and plan gating."""
import json
import re
from datetime import date, datetime, timedelta, timezone

import pytest

from engine import lifeareas
from engine.constants import MARS, SIGN_LORDS
from engine.jyotish_core import build_natal_chart

NOW = datetime(2026, 12, 12, 10, 0, tzinfo=timezone.utc)
CHARTS = {
    "ahmedabad_1994": ("1994-08-17", "06:40", 23.0225, 72.5714),
    "mumbai_1990": ("1990-08-15", "06:30", 19.0760, 72.8777),
    "delhi_2001": ("2001-03-03", "22:15", 28.6139, 77.2090),
}


@pytest.fixture(scope="module")
def natals():
    return {k: build_natal_chart(d, t, la, lo, "Asia/Kolkata", name=k) for k, (d, t, la, lo) in CHARTS.items()}


@pytest.fixture(scope="module")
def readings(natals):
    return {k: lifeareas.readings(n, NOW) for k, n in natals.items()}


def _texts(r: dict):
    yield r["headline"]
    yield from r["summary"]
    for x in r["ranked"]:
        yield x["name"]
        yield from x.get("why", [])
        if x.get("text"):
            yield x["text"]
    for w in r["windows"]:
        yield w["text"]
    for t in r["timeline"]:
        yield t["text"]
    for s in r["sections"]:
        yield from s["items"]


def test_every_area_has_a_full_reading(readings):
    for name, rs in readings.items():
        assert set(rs) == {"career", "money", "love"}
        for area, r in rs.items():
            assert r["area"] == area and r["headline"] and len(r["summary"]) >= 5, (name, area)
            assert r["ranked"] and r["sections"] and r["evidence"] and r["timeline"], (name, area)
            assert all(s["items"] for s in r["sections"]), (name, area)
        assert len(rs["career"]["ranked"]) == 6 and rs["career"]["type"]["items"][0]["label"]
        assert {p["name"] for p in rs["love"]["ranked"]} >= {"Nature", "Look", "Age", "Background", "Likely field of work"}


def test_text_is_plain_and_well_formed(readings):
    for name, rs in readings.items():
        for area, r in rs.items():
            for t in _texts(r):
                assert isinstance(t, str) and t.strip() == t and t, (name, area, t)
                assert "None" not in t and "  " not in t and ".." not in t and "((" not in t, (name, area, t)
                assert t[0].isupper() or t[0].isdigit(), (name, area, t)
                assert not re.search(r"\bit and data\b|\bthe it\b", t), (name, area, t)  # 'IT' keeps its capitals


def test_windows_are_dated_sorted_and_inside_the_horizon(readings, natals):
    for name, rs in readings.items():
        born = date.fromisoformat(CHARTS[name][0])
        for area, r in rs.items():
            starts = [w["start"] for w in r["windows"]]
            assert starts == sorted(starts) and len(set(starts)) == len(starts), (name, area)  # one row per date range
            for w in r["windows"]:
                a, b = date.fromisoformat(w["start"]), date.fromisoformat(w["end"])
                assert NOW.date() <= a < b and a < (NOW + timedelta(days=30.44 * 97)).date(), (name, area, w)
                assert (b - a).days >= 14 or w["open_now"], (name, area, w)
                assert w["items"] and w["strength"] == w["items"][0]["strength"], (name, area, w)
                assert all(i["strength"] in lifeareas.STRENGTH_RANK for i in w["items"]), w
                assert w["age"] == a.year - born.year - ((a.month, a.day) < (born.month, born.day))
                if any(i["kind"] == "marriage" for i in w["items"]):
                    assert w["age"] >= 21
            tl = r["timeline"]
            assert tl[0]["start"] == NOW.date().isoformat()
            assert all(x["end"] <= y["start"] or x["end"] == y["start"] for x, y in zip(tl, tl[1:])), (name, area)
            assert {t["rating"] for t in tl} <= {"peak", "good", "steady", "slow", "testing"}


def test_open_window_reads_as_now(readings):
    rows = [w for rs in readings.values() for r in rs.values() for w in r["windows"] if w["open_now"]]
    assert rows, "the sample charts include a window that is already running"
    assert all(lifeareas.span(w).startswith("now to ") for w in rows)


def test_right_now_line_and_open_window_tell_one_story(readings):
    """A slow chapter with a strong window running inside it must be said in one line, not as two claims that seem to
    contradict each other, and the 'next window' line then points to a future window."""
    seen_open = False
    for areas in readings.values():
        for r in areas.values():
            now = next(x for x in r["summary"] if x.startswith("Right now"))
            nxt = [x for x in r["summary"] if x.startswith("Next ")]
            if r["windows"] and r["windows"][0]["open_now"]:
                seen_open = True
                assert "is open now" in now
                if "slow" in now.split(":")[1] or "testing" in now.split(":")[1]:
                    assert " overall" in now and ", but a shorter window" in now
            assert all("now to" not in x for x in nxt), nxt
    assert seen_open  # the sample charts include an open window, so this test really checks it


def test_readings_are_deterministic(natals):
    n = natals["delhi_2001"]
    assert json.dumps(lifeareas.readings(n, NOW), sort_keys=True) == json.dumps(lifeareas.readings(n, NOW), sort_keys=True)


def test_weak_periods_are_never_called_peaks():
    assert lifeareas.rating(-1.2, 1.0) == "testing"
    assert lifeareas.rating(0.3, 1.0) == "good"      # top of the person's own list but only mildly positive
    assert lifeareas.rating(0.9, 0.8) == "peak"
    assert lifeareas.rating(-0.5, 0.9) == "slow"
    assert lifeareas.rating(0.0, 0.5) == "steady"


def test_classical_rules(natals):
    c = lifeareas.Ctx(natals["ahmedabad_1994"], NOW)
    # Jaimini chara karakas: the Atmakaraka has the highest degree in its sign, the Darakaraka the lowest
    degs = {p: c.P[p]["degree_in_sign"] for p in lifeareas.SEVEN}
    assert c.karaka["AK"] == max(degs, key=degs.get) and c.karaka["DK"] == min(degs, key=degs.get)
    # Upapada never falls in the 12th sign itself or the 7th from it (Jaimini exception)
    for n in natals.values():
        cc = lifeareas.Ctx(n, NOW)
        ul = lifeareas._upapada(cc)
        assert ul not in (cc.sign_of(12), (cc.sign_of(12) + 6) % 12)
    # Varahamihira's rule is part of the career significators
    w, why = lifeareas._career_significators(c)
    assert any("Varahamihira" in r for rs in why.values() for r in rs)
    # the career lord always gets the most basic weight
    assert w[c.lord(10)] > 0


def test_mangal_dosha_cancellation(natals):
    c = lifeareas.Ctx(natals["delhi_2001"], NOW)
    c.signs = dict(c.signs)
    c.signs[MARS] = c.lagna  # Mars in the 1st house
    out = lifeareas._mangal(c)
    assert "Mangal dosha" in out["text"]
    c.signs[MARS] = 0  # Aries, Mars's own sign: the classical cancellation applies
    if (0 - c.lagna) % 12 + 1 in (1, 2, 4, 7, 8, 12) or (0 - c.moon) % 12 + 1 in (1, 2, 4, 7, 8, 12):
        assert lifeareas._mangal(c)["present"] is False


def test_money_reading_has_specifics(readings):
    for rs in readings.values():
        m = rs["money"]
        titles = [s["title"] for s in m["sections"]]
        assert "Where your money goes" in titles and "Investments that suit you" in titles
        inv = next(s for s in m["sections"] if s["title"] == "Investments that suit you")["items"]
        assert "not financial advice" in inv[-1]
        assert m["ranked"][0]["fit"] == "Main source"
        assert any(s.startswith("Where money tends to go: on ") for s in m["summary"])


def test_teaser_hides_the_details(readings):
    for rs in readings.values():
        for r in rs.values():
            t = lifeareas.teaser(r)
            assert t["locked"] and t["headline"] == r["headline"] and len(t["summary"]) == 2
            assert set(t) == {"area", "headline", "summary", "locked", "ranked_title", "ranked", "next_window", "sections"}
            assert all(set(x) == {"name"} for x in t["ranked"]) and all(set(s) == {"title"} for s in t["sections"])
            blob = json.dumps(t)
            assert "evidence" not in blob and all(w["text"] not in blob for w in r["windows"])


def test_signs_and_lords_line_up(natals):
    c = lifeareas.Ctx(natals["mumbai_1990"], NOW)
    for h in range(1, 13):
        assert c.lord(h) == SIGN_LORDS[(c.lagna + h - 1) % 12]
        assert all(c.signs[p] == c.sign_of(h) for p in c.occupants(h))
