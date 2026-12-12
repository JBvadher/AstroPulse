"""Question engine: KP tables, vargas, strength, panchang and the five-pillar analysis."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from engine import kp, oracle, panchang, prashna, vargas
from engine.jyotish_core import build_natal_chart, dasamsa_sign, navamsa_sign
from engine.questions import TOPICS, classify
from handlers.charts import natal_from_birth

IST = ZoneInfo("Asia/Kolkata")


@pytest.fixture(scope="module")
def natal():
    return build_natal_chart("1994-08-21", "06:35", 23.0225, 72.5714, "Asia/Kolkata", name="T", place="Ahmedabad")


# --- KP tables ---------------------------------------------------------------------------------

def test_kp_has_243_subs_and_249_horary_segments():
    subs = kp.sub_table()
    assert len(subs) == 243
    assert float(subs[-1][1]) == pytest.approx(360.0)
    table = kp.horary_table()
    assert len(table) == 249
    assert table[0]["start"] == 0 and table[0]["sub_lord"] == "Ketu" and table[0]["end"] == pytest.approx(7 / 9)
    assert table[1]["sub_lord"] == "Venus" and table[1]["end"] == pytest.approx(3.0)  # 0°46'40" to 3°00'00" Aries
    last = table[-1]
    assert last["sign"] == "Pisces" and last["star_lord"] == "Mercury" and last["sub_lord"] == "Saturn"
    assert last["start"] == pytest.approx(360 - 19 * (40 / 3) / 120) and last["end"] == pytest.approx(360.0)
    # no segment crosses a sign boundary; consecutive and gap-free
    for a, b in zip(table, table[1:]):
        assert a["end"] == pytest.approx(b["start"])
        assert int(a["start"] // 30) == int((a["end"] - 1e-9) // 30)


@pytest.mark.parametrize("lon,star,sub", [
    (0.1, "Ketu", "Ketu"), (1.0, "Ketu", "Venus"), (53.4, "Mars", "Mars"),      # Mrigashira starts 53°20'
    (59.99, "Mars", "Saturn"), (60.01, "Mars", "Mercury"),                       # 60° is a sub boundary (no split)
    (359.9, "Mercury", "Saturn"),
])
def test_star_and_sub_lords(lon, star, sub):
    l = kp.lords_of(lon)
    assert (l["star_lord"], l["sub_lord"]) == (star, sub)


def test_kp_chart_and_significations(natal):
    b = natal["birth"]
    c = kp.build(b["julian_day_ut"], b["latitude"], b["longitude"])
    assert len(c["cusps"]) == 12 and c["system"] == "Placidus"
    # Lahiri and Krishnamurti differ by a few arc-minutes
    assert abs(c["planets"]["Sun"]["longitude"] - natal["planets"]["Sun"]["longitude"]) < 0.2
    for p, houses in c["significations"].items():
        assert houses and all(1 <= h <= 12 for h in houses)
    # a planet signifies the house it occupies
    for p, row in c["planets"].items():
        assert row["house"] in c["significations"][p]
    # nodes own nothing but act as agents of their sign lord
    rahu_lord = c["planets"]["Rahu"]["sign_lord"]
    assert c["planets"][rahu_lord]["house"] in c["significations"]["Rahu"]


def test_horary_chart_fixes_the_ascendant():
    jd = 2461387.0  # Dec 2026
    h = kp.horary_chart(100, jd, 23.0225, 72.5714)
    seg = kp.horary_table()[99]
    assert h["cusps"][0]["longitude"] == pytest.approx(seg["start"], abs=1e-3)
    assert h["cusps"][0]["sub_lord"] == seg["sub_lord"]
    with pytest.raises(ValueError):
        kp.horary_chart(250, jd, 23.0, 72.0)


def test_ruling_planets_include_day_lord():
    jd = kp.eph.jd_from_datetime(datetime(2026, 12, 12, 15, 5, tzinfo=IST))  # a Saturday afternoon
    rp = kp.ruling_planets(jd, 23.0225, 72.5714, IST)
    assert rp["list"][0] == ("Day lord", "Saturn")
    assert len(rp["planets"]) >= 4


def test_ruling_day_lord_before_sunrise_is_previous_day():
    jd = kp.eph.jd_from_datetime(datetime(2026, 12, 13, 5, 0, tzinfo=IST))  # Sunday 05:00, before sunrise
    assert kp.day_lord(jd, 23.0225, 72.5714, IST) == "Saturn"


# --- vargas -------------------------------------------------------------------------------------

def test_vargas_match_existing_d9_d10():
    for i in range(0, 3600, 7):
        lon = i / 10
        assert vargas.d9(lon) == navamsa_sign(lon)
        assert vargas.d10(lon) == dasamsa_sign(lon)


@pytest.mark.parametrize("lon,n,sign", [
    (5.0, 2, 4), (20.0, 2, 3), (35.0, 2, 3), (50.0, 2, 4),           # hora: odd sign Sun first, even sign Moon first
    (12.0, 3, 4), (25.0, 3, 8),                                       # drekkana 5th and 9th
    (8.0, 4, 3),                                                      # chaturthamsa 4th
    (31.0, 7, 7),                                                     # Taurus (even): saptamsa starts from Scorpio
    (0.5, 16, 0), (30.5, 16, 4), (60.5, 16, 8),                       # D16 movable Aries, fixed Leo, dual Sag
    (0.5, 20, 0), (30.5, 20, 8), (60.5, 20, 4),                       # D20 movable Aries, fixed Sag, dual Leo
    (0.5, 24, 4), (30.5, 24, 3),                                      # D24 odd from Leo, even from Cancer
    (30.5, 27, 3), (60.5, 27, 6), (90.5, 27, 9),                      # D27 earth Cancer, air Libra, water Capricorn
    (3.0, 30, 0), (7.0, 30, 10), (15.0, 30, 8), (20.0, 30, 2), (27.0, 30, 6),   # D30 odd sign
    (33.0, 30, 1), (40.0, 30, 5), (45.0, 30, 11), (52.0, 30, 9), (58.0, 30, 7), # D30 even sign
    (30.5, 40, 6), (30.5, 45, 4), (29.9, 60, 11),
])
def test_varga_rules(lon, n, sign):
    assert vargas.varga_sign(lon, n) == sign


# --- panchang ------------------------------------------------------------------------------------

def test_panchang_fields():
    jd = kp.eph.jd_from_datetime(datetime(2026, 12, 20, 10, 0, tzinfo=IST))
    p = panchang.panchang(jd, 23.0225, 72.5714, IST)
    assert p["vara"] == "Sunday" and p["paksha"] in ("Shukla", "Krishna")
    assert p["nakshatra_class"] in panchang.CLASS_USE
    assert p["rahu_kaal"] and p["rahu_kaal"]["start"] < p["rahu_kaal"]["end"]
    assert panchang.tara_bala(0, 1)["tara"] == "Sampat" and panchang.tara_bala(0, 6)["tara"] == "Naidhana"
    assert panchang.chandra_bala(0, 3)["bad"] and panchang.chandra_bala(0, 2)["good"]


# --- topics ----------------------------------------------------------------------------------------

def test_topics_are_consistent():
    for t in TOPICS.values():
        assert not (t.yes & t.deny), t.key
        assert 1 <= t.kp_cusp <= 12 and t.houses
    assert classify("I have an exam on 20 Dec, will I pass?") == "exam"
    assert classify("A business person offered me a partnership, should I take it?") == "partnership"
    assert classify("When will I get married?") == "marriage"
    assert classify("Will I clear UPSC this year?") == "competitive_exam"


# --- the analysis ------------------------------------------------------------------------------------

def test_exam_analysis_is_complete_and_cited(natal):
    a = prashna.analyse(natal, "Exam on 20 Dec, will I pass?", "exam",
                        target=datetime(2026, 12, 20, 10, 0, tzinfo=IST),
                        asked_at=datetime(2026, 12, 12, 15, 5, tzinfo=IST))
    assert set(a["pillars"]) == set(prashna.PILLARS)
    assert abs(sum(p["weight"] for p in a["pillars"].values()) - 1) < 0.005
    assert a["consensus"]["label"] in oracle.VERDICTS
    ids = [e["id"] for e in a["evidence"]]
    assert len(ids) == len(set(ids)) and len(ids) > 15
    for k in prashna.PILLARS:
        assert any(e["pillar"] == k for e in a["evidence"])
    assert [c["level"] for c in a["pillars"]["dasha"]["chain"]] == ["Mahadasha", "Antardasha", "Pratyantardasha", "Sookshma"]
    d = prashna.dossier(a, natal)
    assert "CONSENSUS" in d and "[K1]" in d and "[D1]" in d and "[P1]" in d
    assert len(d) < 20000


def test_question_without_date_gets_timing_windows(natal):
    a = prashna.analyse(natal, "When will I get married?", "marriage",
                        asked_at=datetime(2026, 12, 12, 15, 5, tzinfo=IST))
    assert a["target"] is None
    for w in a["timing_windows"]:
        assert w["start"] <= w["end"] and w["score"] >= 0.9
    text = oracle.dossier_with_windows(prashna.dossier(a, natal), a)
    for i in range(len(a["timing_windows"])):
        assert f"[W{i + 1}]" in text


def test_natal_pillars_do_not_depend_on_when_you_ask(natal):
    """Only the prashna pillar may change with the moment of asking."""
    kw = dict(target=datetime(2027, 3, 10, 11, 0, tzinfo=IST))
    a1 = prashna.analyse(natal, "q", "partnership", asked_at=datetime(2026, 12, 12, 9, 0, tzinfo=IST), **kw)
    a2 = prashna.analyse(natal, "q", "partnership", asked_at=datetime(2026, 12, 14, 18, 30, tzinfo=IST), **kw)
    for k in ("natal", "kp", "dasha", "transit"):
        assert a1["pillars"][k]["score"] == a2["pillars"][k]["score"], k


def test_horary_number_is_used(natal):
    a = prashna.analyse(natal, "Should I take this partnership?", "partnership",
                        asked_at=datetime(2026, 12, 12, 15, 5, tzinfo=IST), horary_number=137)
    assert a["pillars"]["prashna"]["number"] == 137
    assert any("horary number 137" in e["text"] for e in a["evidence"])


def test_every_topic_runs(natal):
    for key in TOPICS:
        a = prashna.analyse(natal, "q", key, asked_at=datetime(2026, 12, 12, 15, 5, tzinfo=IST))
        assert -2 <= a["consensus"]["score"] <= 2


# --- the answer checker ---------------------------------------------------------------------------

def _ans(**over):
    base = dict(lean="likely_yes", verdict="Favourable", confidence="medium", headline="h", summary="s",
                reasons_for=[oracle.Reason(point="p", evidence=["K2"])], reasons_against=[], timing=[],
                advice=[], remedies=[], caveats=["c"])
    base.update(over)
    return oracle.Answer(**base)


def test_checker_rejects_invented_evidence_and_verdict_jumps(natal):
    a = prashna.analyse(natal, "q", "exam", target=datetime(2026, 12, 20, 10, 0, tzinfo=IST),
                        asked_at=datetime(2026, 12, 12, 15, 5, tzinfo=IST))
    a["consensus"]["label"] = "Favourable"
    assert oracle.check(_ans(), a) == []
    assert oracle.check(_ans(reasons_for=[oracle.Reason(point="Jupiter in 5th", evidence=["K999"])]), a)
    assert oracle.check(_ans(reasons_for=[oracle.Reason(point="no cite", evidence=[])]), a)
    assert oracle.check(_ans(verdict="Unfavourable"), a)            # two steps away
    assert oracle.check(_ans(verdict="Mixed"), a) == []             # one step is allowed
    bad_timing = [oracle.Window(period="March 2027", why="x", evidence=["N1"])]
    assert oracle.check(_ans(timing=bad_timing), a)
    fb = oracle.fallback_answer(a)
    assert fb["verdict"] == "Favourable" and fb["engine_only"]


# ---------------------------------------------------------------- evaluation rounds: regressions found and fixed

def test_routing_fallback_word_boundaries_and_new_topics():
    from engine.questions import classify
    assert classify("Where is my career heading overall?") == "job"          # "car" is not inside "career"
    assert classify("Will I settle abroad?") == "settle_abroad"
    assert classify("Will my visa for Canada be approved?") == "travel_abroad"
    assert classify("When will I be free of my debts?") == "loan"
    assert classify("Will my home loan be approved?") == "loan"
    assert classify("Will the property dispute with my brother be settled in my favour?") == "litigation"
    assert classify("Kya mujhe naukri milegi is saal?") == "job"
    assert classify("Will I get promoted at work in the next six months?") == "promotion"


def test_find_date_reads_natural_dates():
    from datetime import date
    from engine.questions import find_date
    today = date(2026, 12, 12)
    assert find_date("I have an exam on 20 March, will I pass?", today) == "2027-03-20"
    assert find_date("exam on March 20th", today) == "2027-03-20"
    assert find_date("hearing on 05/04/2027", today) == "2027-04-05"      # day first, as written in India
    assert find_date("signing on 2027-01-15", today) == "2027-01-15"
    assert find_date("may I pass?", today) is None


def test_debilitated_venus_is_not_cancelled_by_default():
    """Venus in Virgo: Mercury both rules Virgo and exalts there, so 'mutual kendras' must not fire on itself."""
    from engine.jyotish_core import neechabhanga
    planets = {p: {"sign_index": s, "dignity": "neutral", "d9_dignity": "neutral"}
               for p, s in {"Sun": 0, "Moon": 1, "Mars": 2, "Mercury": 4, "Jupiter": 3, "Venus": 5, "Saturn": 9,
                            "Rahu": 10, "Ketu": 4}.items()}
    planets["Venus"]["dignity"] = "debilitated"
    # Lagna Aries (0), Moon in Taurus: Mercury in Leo is 5th from Lagna and 4th from Moon -> a real kendra reason
    assert neechabhanga("Venus", planets, 0) == ["Mercury (lord of debilitation sign) is in a kendra from Lagna/Moon"]
    planets["Mercury"]["sign_index"] = 7   # Scorpio: 8th from Lagna, 7th from Moon (kendra from Moon)
    planets["Moon"]["sign_index"] = 2      # now Moon in Gemini: Scorpio is 6th from it, 8th from Lagna
    assert neechabhanga("Venus", planets, 0) == []


def test_every_topic_is_calibrated():
    from engine import calibration
    from engine.questions import TOPICS
    for pillar in ("natal", "prashna", "dasha", "dasha_now", "transit", "transit_now"):
        missing = set(TOPICS) - set(calibration.PILLAR_STATS.get(pillar, {}))
        assert not missing, f"run scripts/calibrate.py: {pillar} has no baseline for {missing}"
    assert calibration.CONSENSUS_SD > 0 and set(calibration.PLANET_MEAN) >= {"Sun", "Venus", "Ketu"}


def test_verdicts_are_not_one_sided():
    """Round 1 of the evaluation found 'yes' for 503 of 504 questions; the calibrated engine must use the whole scale."""
    labels = set()
    asked = datetime(2026, 12, 12, 13, 0, tzinfo=ZoneInfo("Asia/Kolkata"))
    for i, (d, t) in enumerate([("1990-08-15", "06:30:00"), ("1985-01-26", "23:10:00"), ("1978-11-03", "04:45:00"),
                                ("2002-02-19", "17:40:00"), ("1962-06-30", "09:20:00")]):
        natal = natal_from_birth({"name": "x", "date": d, "time": t, "place": "Mumbai", "latitude": 19.076,
                                  "longitude": 72.8777, "timezone": "Asia/Kolkata", "ayanamsa": "lahiri"})
        for k in ("exam", "job", "marriage", "partnership", "travel_abroad", "health", "litigation"):
            labels.add(prashna.analyse(natal, "q", k, asked_at=asked + timedelta(days=i * 9))["consensus"]["label"])
    assert {"Favourable", "Unfavourable"} <= labels or len(labels) >= 3
