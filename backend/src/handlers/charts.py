"""Chart pipeline shared by the API and the worker."""
from __future__ import annotations

from datetime import timedelta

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


def blueprint_response(natal: dict, now) -> dict:
    """What the frontend renders: natal chart, live transits and upcoming events."""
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
        "upcoming": [{**e.to_dict(), "analysis": _analysis(e, natal)} for e in sorted(ups, key=lambda e: e.exact_utc)],
    }


def _analysis(event, natal: dict) -> dict | None:
    """Full written analysis for the website (same content as the alert email)."""
    try:
        r = deterministic_report(event, natal)
    except Exception:  # noqa: BLE001 - never fail the chart because of one event's write-up
        return None
    return {k: r[k] for k in ("tone", "mechanics", "domains", "timeline", "dos", "donts", "remedies", "deep")}
