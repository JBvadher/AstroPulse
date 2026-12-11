"""Transit-scanner tests against published astronomical/panchang reference events."""
from datetime import datetime, timedelta, timezone

import pytest

from engine import ephemeris as eph
from engine.constants import SIGNS
from engine.jyotish_core import build_natal_chart
from engine.transit_scanner import Sky, filter_due, sade_sati_status, scan_user


def utc(*a):
    return datetime(*a, tzinfo=timezone.utc)


def dt(jd):
    return eph.datetime_from_jd(jd)


def close(a, b, hours):
    return abs((a - b).total_seconds()) <= hours * 3600


@pytest.fixture(scope="module")
def sky2025():
    return Sky(utc(2025, 1, 1), utc(2026, 1, 1))


@pytest.mark.parametrize("planet,sign,when", [
    ("Saturn", "Pisces", utc(2025, 3, 29, 16, 15)),     # 29 Mar 2025, 21:45 IST
    ("Jupiter", "Gemini", utc(2025, 5, 14, 17, 7)),      # 14 May 2025, ~22:36 IST
    ("Rahu", "Aquarius", utc(2025, 5, 18, 14, 0)),       # 18 May 2025 (mean node)
    ("Ketu", "Leo", utc(2025, 5, 18, 14, 0)),
    ("Jupiter", "Cancer", utc(2025, 10, 18, 14, 0)),     # atichari Jupiter, 18 Oct 2025
])
def test_sign_ingresses(sky2025, planet, sign, when):
    hits = [i for i in sky2025.sign_ingresses() if i["planet"] == planet and SIGNS[i["to_sign"]] == sign]
    assert hits, f"{planet} → {sign} not found"
    assert any(close(dt(i["jd"]), when, 12) for i in hits)


def test_retrograde_reentry(sky2025):
    hits = [i for i in sky2025.sign_ingresses() if i["planet"] == "Jupiter" and SIGNS[i["to_sign"]] == "Gemini"
            and i["direction"] == "retrograde"]
    assert len(hits) == 1 and close(dt(hits[0]["jd"]), utc(2025, 12, 5, 12), 24)


def test_nodes_do_not_produce_duplicate_ingresses(sky2025):
    rahu = [i for i in sky2025.sign_ingresses() if i["planet"] == "Rahu"]
    assert len(rahu) == 1


@pytest.mark.parametrize("planet,kind,when", [
    ("Mercury", "retrograde", utc(2025, 3, 15, 6, 46)),
    ("Venus", "retrograde", utc(2025, 3, 2, 0, 36)),
    ("Saturn", "retrograde", utc(2025, 7, 13, 4)),
    ("Jupiter", "retrograde", utc(2025, 11, 11, 16)),
    ("Saturn", "direct", utc(2025, 11, 28, 4)),
])
def test_stations(sky2025, planet, kind, when):
    hits = [s for s in sky2025.stations() if s["planet"] == planet and s["kind"] == kind]
    assert any(close(dt(s["jd"]), when, 12) for s in hits)


def test_mercury_stations_2024():
    sky = Sky(utc(2024, 3, 20), utc(2024, 5, 1))
    st = {(s["planet"], s["kind"]): dt(s["jd"]) for s in sky.stations() if s["planet"] == "Mercury"}
    assert close(st[("Mercury", "retrograde")], utc(2024, 4, 1, 22, 14), 3)
    assert close(st[("Mercury", "direct")], utc(2024, 4, 25, 12, 54), 3)


@pytest.mark.parametrize("start,when,solar,kind", [
    (utc(2024, 4, 1), utc(2024, 4, 8, 18, 17), True, "total"),
    (utc(2025, 3, 1), utc(2025, 3, 14, 6, 59), False, "total"),
    (utc(2025, 9, 1), utc(2025, 9, 7, 18, 12), False, "total"),
    (utc(2026, 8, 1), utc(2026, 8, 12, 17, 46), True, "total"),
    (utc(2026, 2, 1), utc(2026, 2, 17, 12, 12), True, "annular"),
])
def test_eclipses(start, when, solar, kind):
    ecl = Sky(start, start + timedelta(days=20)).eclipses()
    hit = [e for e in ecl if e["solar"] == solar and close(dt(e["jd"]), when, 0.25)]
    assert hit and hit[0]["kind"] == kind


def test_lunations():
    lun = Sky(utc(2025, 1, 10), utc(2025, 2, 1)).lunations()
    new = [dt(l["jd"]) for l in lun if l["kind"].startswith("Amavasya")]
    full = [dt(l["jd"]) for l in lun if l["kind"].startswith("Purnima")]
    assert any(close(t, utc(2025, 1, 29, 12, 36), 0.1) for t in new)
    assert any(close(t, utc(2025, 1, 13, 22, 27), 0.1) for t in full)


def test_sade_sati_phases():
    natal = {"moon_sign_index": 4}  # Moon in Leo
    assert "rising" in sade_sati_status(natal, 3)["phase"]
    assert "peak" in sade_sati_status(natal, 4)["phase"]
    assert "setting" in sade_sati_status(natal, 5)["phase"]
    assert "Ashtama" in sade_sati_status(natal, 11)["phase"]
    assert "Kantaka" in sade_sati_status(natal, 7)["phase"]
    assert sade_sati_status(natal, 6) is None


@pytest.fixture(scope="module")
def chart():
    return build_natal_chart("1990-01-15", "10:30:00", 19.076, 72.8777, "Asia/Kolkata", name="Test")


def test_scan_user_covers_all_event_families(chart, sky2025):
    events = scan_user(chart, sky2025)
    types = {e.type for e in events}
    for t in ("ingress", "nakshatra_ingress", "gandanta", "station", "combustion", "eclipse", "lunation",
              "conjunction", "aspect", "kakshya", "dasha_change"):
        assert t in types, t
    assert all(1 <= e.severity <= 10 for e in events)
    # Moon in Leo + Saturn into Pisces (8th from Moon) = Ashtama Shani
    sat = [e for e in events if e.type == "ingress" and e.planet == "Saturn" and e.target == "Pisces"]
    assert sat and "shani_dosha_transit" in sat[0].tags and sat[0].severity >= 7


def test_contact_exactness(chart, sky2025):
    """At the reported exact time the transit planet must sit on the required degree."""
    events = [e for e in scan_user(chart, sky2025) if e.type in ("conjunction", "aspect", "return")]
    assert events
    for e in events:
        jd = eph.jd_from_datetime(e.exact_dt)
        n = e.details["aspect_house"]
        target = e.details["natal_target_longitude"]
        lon = eph.longitude(jd, e.planet)
        diff = abs(((lon + (n - 1) * 30 - target) + 180) % 360 - 180)
        assert diff < 0.01, (e.title, diff)


def test_dasha_sync_boost(chart, sky2025):
    events = scan_user(chart, sky2025)
    synced = [e for e in events if "dasha_sync" in e.tags]
    assert synced and all(e.details.get("dasha_sync") for e in synced)


def test_filter_due_and_staleness(chart):
    now = utc(2025, 3, 27)
    sky = Sky(now - timedelta(hours=36), now + timedelta(days=16))
    events = scan_user(chart, sky)
    due = filter_due(events, now, timedelta(hours=6), 5)
    assert due
    for e in due:
        assert e.alert_dt <= now + timedelta(hours=6)
        assert e.exact_dt >= now - timedelta(hours=36)
    # Saturn's ingress on 29 Mar (lead 7 days) is due on 27 Mar
    assert any(e.type == "ingress" and e.planet == "Saturn" for e in due)
