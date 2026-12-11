"""Natal-engine tests: classical rules and published reference charts."""
import random

import pytest

from engine import ephemeris as eph
from engine.constants import BAV_TOTALS, LAGNA, SAV_TOTAL, SEVEN_PLANETS
from engine.jyotish_core import (
    active_dasha, ashtakavarga, build_natal_chart, dasamsa_sign, functional_nature,
    is_pushkara_navamsa, kakshya, nakshatra_info, navamsa_sign, vimshottari,
)
from datetime import datetime, timezone


def test_ephemeris_files_are_bundled():
    assert eph.ephemeris_source() == "swiss"


def test_lahiri_ayanamsa_at_j2000():
    # Lahiri (Chitrapaksha) at J2000.0 is 23°51' (≈23.85°) in the Indian Astronomical Ephemeris.
    assert eph.ayanamsa_value(2451545.0) == pytest.approx(23.857, abs=0.005)


@pytest.mark.parametrize("lon,name,pada,lord", [
    (0.0, "Ashwini", 1, "Ketu"),
    (13.3334, "Bharani", 1, "Venus"),
    (40.0, "Rohini", 1, "Moon"),           # 10° Taurus starts Rohini
    (120.0, "Magha", 1, "Ketu"),
    (240.0, "Mula", 1, "Ketu"),
    (359.99, "Revati", 4, "Mercury"),
])
def test_nakshatra_boundaries(lon, name, pada, lord):
    n = nakshatra_info(lon)
    assert (n["name"], n["pada"], n["lord"]) == (name, pada, lord)


@pytest.mark.parametrize("lon,sign", [
    (0.0, 0), (3.4, 1), (29.9, 8),         # Aries: Aries..Sagittarius
    (30.0, 9),                             # Taurus starts from Capricorn
    (60.0, 6),                             # Gemini starts from Libra
    (90.0, 3),                             # Cancer starts from Cancer
    (359.9, 11),                           # last navamsa is Pisces (Vargottama)
])
def test_navamsa(lon, sign):
    assert navamsa_sign(lon) == sign


@pytest.mark.parametrize("lon,sign", [
    (0.0, 0), (29.0, 9),                   # odd sign: from itself
    (30.0, 9), (59.0, 6),                  # even sign (Taurus): from 9th = Capricorn
])
def test_dasamsa(lon, sign):
    assert dasamsa_sign(lon) == sign


def test_pushkara_navamsa():
    assert is_pushkara_navamsa(21.0)          # Aries 21° -> Libra navamsa
    assert not is_pushkara_navamsa(1.0)
    assert is_pushkara_navamsa(90 + 1.0)      # Cancer 1° -> Cancer navamsa


def test_kakshya_order():
    assert [kakshya(i * 3.75 + 0.1)["lord"] for i in range(8)] == [
        "Saturn", "Jupiter", "Mars", "Sun", "Venus", "Mercury", "Moon", "Lagna"]


def test_ashtakavarga_totals_are_invariant():
    rng = random.Random(7)
    for _ in range(200):
        pos = {p: rng.randrange(12) for p in SEVEN_PLANETS}
        pos[LAGNA] = rng.randrange(12)
        av = ashtakavarga(pos)
        for p, total in BAV_TOTALS.items():
            assert sum(av["bav"][p]) == total
            assert sum(len(d) for d in av["prastara"][p]) == total
        assert av["sav_total"] == SAV_TOTAL == 337
        assert all(0 <= b <= 8 for p in av["bav"] for b in av["bav"][p])


def test_vimshottari_balance_and_span():
    birth = datetime(2000, 1, 1, tzinfo=timezone.utc)
    t = vimshottari(0.0, birth)                      # Moon at 0° Ashwini -> full Ketu MD
    assert t["birth_dasha_lord"] == "Ketu"
    assert t["balance_at_birth_years"] == pytest.approx(7.0)
    rohini_mid = 40.0 + 13.3333333 / 2             # halfway through Rohini -> 5 of 10 Moon years left
    t = vimshottari(rohini_mid, birth, years_span=125)
    assert t["birth_dasha_lord"] == "Moon"
    assert t["balance_at_birth_years"] == pytest.approx(5.0, abs=1e-4)
    md = t["mahadashas"]
    first9 = md[:9]
    span = (datetime.fromisoformat(first9[-1]["end"]) - datetime.fromisoformat(first9[0]["start"])).days
    assert span == pytest.approx(120 * 365.25, abs=1)
    # Antardashas tile the Mahadasha exactly
    for m in first9:
        assert m["sub"][0]["start"] == m["start"]
        assert m["sub"][-1]["end"][:19] == m["end"][:19]
        assert m["sub"][0]["lord"] == m["lord"]
    ad = active_dasha(t, birth)
    assert ad["mahadasha"]["lord"] == "Moon"
    assert set(ad) == {"mahadasha", "antardasha", "pratyantardasha"}


@pytest.mark.parametrize("lagna,planet,nature", [
    (1, "Saturn", "Yogakaraka"),     # Taurus
    (6, "Saturn", "Yogakaraka"),     # Libra
    (3, "Mars", "Yogakaraka"),       # Cancer
    (4, "Mars", "Yogakaraka"),       # Leo
    (9, "Venus", "Yogakaraka"),      # Capricorn
    (10, "Venus", "Yogakaraka"),     # Aquarius
    (0, "Jupiter", "Functional Benefic"),  # Aries: 9th lord
    (0, "Mercury", "Functional Malefic"),  # Aries: 3rd & 6th lord
    (1, "Jupiter", "Functional Malefic"),  # Taurus: 8th & 11th lord
    (2, "Saturn", "Mixed"),          # Gemini: 8th & 9th lord
])
def test_functional_nature(lagna, planet, nature):
    assert functional_nature(lagna)[planet]["nature"] == nature


def test_maraka_and_badhaka_tags():
    fn = functional_nature(0)  # Aries: Venus rules 2 & 7 (Maraka); movable -> 11th lord Saturn is Badhaka
    assert "Maraka" in fn["Venus"]["tags"]
    assert "Badhaka" in fn["Saturn"]["tags"]


def test_reference_chart_indira_gandhi():
    # 19 Nov 1917, 23:11 IST, Allahabad – widely published: Cancer Lagna, Moon in Capricorn (Uttara Ashadha).
    c = build_natal_chart("1917-11-19", "23:11:00", 25.4358, 81.8463, "Asia/Kolkata")
    assert c["lagna"]["sign"] == "Cancer"
    assert c["planets"]["Moon"]["sign"] == "Capricorn"
    assert c["planets"]["Moon"]["nakshatra"]["name"] == "Uttara Ashadha"
    assert c["planets"]["Sun"]["sign"] == "Scorpio"
    assert c["ashtakavarga"]["sav_total"] == 337


def test_reference_chart_vivekananda_uses_historical_offset():
    # 12 Jan 1863, 06:33 local mean time, Kolkata – Sagittarius Lagna, Moon in Virgo.
    c = build_natal_chart("1863-01-12", "06:33:00", 22.5726, 88.3639, "Asia/Kolkata")
    assert c["birth"]["utc_iso"].startswith("1863-01-12T00:39:40")  # tzdata HMT +5:53:20
    assert c["lagna"]["sign"] == "Sagittarius"
    assert c["planets"]["Moon"]["sign"] == "Virgo"


def test_full_chart_shape_and_flags():
    c = build_natal_chart("1990-01-15", "10:30:00", 19.076, 72.8777, "Asia/Kolkata")
    p = c["planets"]
    assert p["Venus"]["retrograde"] and p["Jupiter"]["retrograde"]       # both retrograde in Jan 1990
    assert p["Venus"]["combust"]                                          # ~6° from the Sun, retro orb 8°
    assert p["Ketu"]["longitude"] == pytest.approx((p["Rahu"]["longitude"] + 180) % 360, abs=1e-6)
    assert all(p[x]["vargottama"] == (p[x]["d9_sign"] == p[x]["sign"]) for x in p)
    assert len(c["houses"]) == 12 and sum(h["sav"] for h in c["houses"]) == 337


def test_dst_ambiguity_warning():
    # 2021-11-07 01:30 occurs twice in New York.
    c = build_natal_chart("2021-11-07", "01:30:00", 40.71, -74.0, "America/New_York")
    assert c["warnings"]
