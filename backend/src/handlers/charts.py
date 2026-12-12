"""Chart pipeline shared by the API and the worker."""
from __future__ import annotations

import logging
from datetime import timedelta

from engine import lifeareas
from engine.jyotish_core import build_natal_chart
from engine.synthesizer import deterministic_report
from engine.transit_scanner import Sky, current_transits, scan_user

UPCOMING_DAYS = 45


def natal_from_birth(b: dict) -> dict:
    return build_natal_chart(
        b["date"], b["time"], float(b["latitude"]), float(b["longitude"]), b["timezone"],
        ayanamsa=b.get("ayanamsa", "lahiri"), name=b.get("name"), place=b.get("place"),
    )


def upcoming_events(natal: dict, now, days: int = UPCOMING_DAYS, min_severity: int = 5):
    sky = Sky(now, now + timedelta(days=days), natal.get("ayanamsa", "lahiri"))
    return [e for e in scan_user(natal, sky) if e.severity >= min_severity]


FREE_ANALYSES = 1  # the first upcoming event's full report is free


def blueprint_response(natal: dict, now, level: str = "premium") -> dict:
    """What the frontend renders: natal chart, live transits and upcoming events.
    On the free plan only the first event carries its full analysis; the rest are marked locked."""
    ups = upcoming_events(natal, now)
    natal_view = dict(natal)
    natal_view["ashtakavarga"] = {k: v for k, v in natal["ashtakavarga"].items() if k != "prastara"}
    natal_view["dashas"] = {k: v for k, v in natal["dashas"].items() if k != "mahadashas"}
    natal_view["dashas"]["mahadashas"] = [
        {"lord": m["lord"], "start": m["start"], "end": m["end"],
         "sub": [{"lord": a["lord"], "start": a["start"], "end": a["end"]} for a in m.get("sub", [])]}
        for m in natal["dashas"]["mahadashas"]
    ]
    return {
        "natal": natal_view,
        "transits": current_transits(natal, now),
        "upcoming": [
            {**e.to_dict(), "analysis": _analysis(e, natal)} if level != "free" or i < FREE_ANALYSES
            else {**e.to_dict(), "analysis": None, "locked": True}
            for i, e in enumerate(sorted(ups, key=lambda e: e.exact_utc))
        ],
        "life": _life(natal, now, level),
        "plan": level,
    }


def _life(natal: dict, now, level: str) -> dict | None:
    """Deep career, money and love readings. The free plan gets a teaser (headline, overview, top items by name and
    when the next window opens); the details are computed here, never sent, so they cannot be read from the page."""
    try:
        r = lifeareas.readings(natal, now)
    except Exception:  # noqa: BLE001 - the chart must still render if a life reading fails
        logging.getLogger().exception("life-area readings failed")
        return None
    return {k: lifeareas.teaser(v) for k, v in r.items()} if level == "free" else r


def _analysis(event, natal: dict) -> dict | None:
    """Full written analysis for the website (same content as the alert email)."""
    try:
        r = deterministic_report(event, natal)
    except Exception:  # noqa: BLE001 - never fail the chart because of one event's write-up
        return None
    return {k: r[k] for k in ("tone", "mechanics", "domains", "timeline", "dos", "donts", "remedies", "deep")}
