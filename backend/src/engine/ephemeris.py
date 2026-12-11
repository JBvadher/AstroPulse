"""Thin wrapper around Swiss Ephemeris (pyswisseph).

* Uses the bundled ``.se1`` files in ``src/ephe`` (1800–2399 CE) so Lambda never
  depends on a downloaded ephemeris path. If they are missing, Swiss Ephemeris
  silently falls back to its built-in Moshier model (still sub-arc-second for
  planets), and :func:`ephemeris_source` reports which one is in use.
* All positions are **sidereal** using the configured ayanamsa (Lahiri default).
"""
from __future__ import annotations

import os
import threading
from datetime import datetime, timezone
from functools import lru_cache

import swisseph as swe

from .constants import (
    JUPITER, KETU, MARS, MERCURY, MOON, RAHU, SATURN, SUN, VENUS,
)

EPHE_PATH = os.environ.get(
    "ASTROPULSE_EPHE_PATH",
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ephe"),
)

AYANAMSAS = {
    "lahiri": swe.SIDM_LAHIRI,
    "raman": swe.SIDM_RAMAN,
    "krishnamurti": swe.SIDM_KRISHNAMURTI,
    "true_chitrapaksha": swe.SIDM_TRUE_CITRA,
    "yukteshwar": swe.SIDM_YUKTESHWAR,
}
DEFAULT_AYANAMSA = "lahiri"

# "mean" or "true" (osculating) lunar node. Mean is the default because it is
# what most Indian panchangs (and therefore users) quote for Rahu/Ketu transit
# dates, and it does not wobble back and forth across boundaries.
NODE_TYPE = os.environ.get("ASTROPULSE_NODE_TYPE", "mean").lower()

SWE_IDS = {
    SUN: swe.SUN, MOON: swe.MOON, MARS: swe.MARS, MERCURY: swe.MERCURY,
    JUPITER: swe.JUPITER, VENUS: swe.VENUS, SATURN: swe.SATURN,
}

_lock = threading.Lock()
_state = {"ayanamsa": None}


def _setup(ayanamsa: str) -> None:
    """Configure swisseph globals (path + sidereal mode). Cheap if unchanged."""
    if _state["ayanamsa"] == ayanamsa:
        return
    with _lock:
        swe.set_ephe_path(EPHE_PATH)
        swe.set_sid_mode(AYANAMSAS[ayanamsa], 0, 0)
        _state["ayanamsa"] = ayanamsa


def ephemeris_source() -> str:
    """Return 'swiss' if the .se1 files are being used, else 'moshier'."""
    _setup(_state["ayanamsa"] or DEFAULT_AYANAMSA)
    _, _, retflag = _calc(2451545.0, swe.SUN, swe.FLG_SWIEPH | swe.FLG_SPEED)
    return "swiss" if retflag & swe.FLG_SWIEPH else "moshier"


def _calc(jd_ut: float, body: int, flags: int):
    xx, retflag = swe.calc_ut(jd_ut, body, flags)
    return xx, None, retflag


# --- time helpers -------------------------------------------------------------

def jd_from_datetime(dt: datetime) -> float:
    """Julian Day (UT) from a timezone-aware datetime."""
    if dt.tzinfo is None:
        raise ValueError("datetime must be timezone-aware")
    u = dt.astimezone(timezone.utc)
    hour = u.hour + u.minute / 60 + (u.second + u.microsecond / 1e6) / 3600
    return swe.julday(u.year, u.month, u.day, hour, swe.GREG_CAL)


def datetime_from_jd(jd_ut: float) -> datetime:
    y, m, d, h = swe.revjul(jd_ut, swe.GREG_CAL)
    total_seconds = round(h * 3600)
    hh, rem = divmod(total_seconds, 3600)
    mm, ss = divmod(rem, 60)
    base = datetime(y, m, d, tzinfo=timezone.utc)
    from datetime import timedelta
    return base + timedelta(hours=hh, minutes=mm, seconds=ss)


# --- positions -----------------------------------------------------------------

FLAGS = swe.FLG_SWIEPH | swe.FLG_SPEED | swe.FLG_SIDEREAL


@lru_cache(maxsize=200_000)
def position(jd_ut: float, planet: str, ayanamsa: str = DEFAULT_AYANAMSA) -> tuple[float, float, float]:
    """Sidereal (longitude, latitude, speed deg/day) of a planet at jd_ut."""
    _setup(ayanamsa)
    if planet in SWE_IDS:
        xx, _, _ = _calc(jd_ut, SWE_IDS[planet], FLAGS)
        return xx[0] % 360.0, xx[1], xx[3]
    node = swe.TRUE_NODE if NODE_TYPE == "true" else swe.MEAN_NODE
    xx, _, _ = _calc(jd_ut, node, FLAGS)
    if planet == RAHU:
        return xx[0] % 360.0, 0.0, xx[3]
    if planet == KETU:
        return (xx[0] + 180.0) % 360.0, 0.0, xx[3]
    raise KeyError(planet)


def longitude(jd_ut: float, planet: str, ayanamsa: str = DEFAULT_AYANAMSA) -> float:
    return position(jd_ut, planet, ayanamsa)[0]


def speed(jd_ut: float, planet: str, ayanamsa: str = DEFAULT_AYANAMSA) -> float:
    return position(jd_ut, planet, ayanamsa)[2]


def ayanamsa_value(jd_ut: float, ayanamsa: str = DEFAULT_AYANAMSA) -> float:
    _setup(ayanamsa)
    return swe.get_ayanamsa_ut(jd_ut)


def ascendant_and_cusps(jd_ut: float, lat: float, lon: float, ayanamsa: str = DEFAULT_AYANAMSA):
    """Sidereal ascendant, MC and Sripati (Porphyry) bhava cusps."""
    _setup(ayanamsa)
    cusps, ascmc = swe.houses_ex(jd_ut, lat, lon, b"O", swe.FLG_SIDEREAL)
    return ascmc[0] % 360.0, ascmc[1] % 360.0, [c % 360.0 for c in cusps[:12]]


# --- eclipses ------------------------------------------------------------------

def next_solar_eclipse(jd_ut: float) -> tuple[float, int]:
    """Return (jd of maximum, swe eclipse type flags) of next global solar eclipse."""
    _setup(_state["ayanamsa"] or DEFAULT_AYANAMSA)
    retflag, tret = swe.sol_eclipse_when_glob(jd_ut, swe.FLG_SWIEPH, 0, False)
    return tret[0], retflag


def next_lunar_eclipse(jd_ut: float) -> tuple[float, int]:
    _setup(_state["ayanamsa"] or DEFAULT_AYANAMSA)
    retflag, tret = swe.lun_eclipse_when(jd_ut, swe.FLG_SWIEPH, 0, False)
    return tret[0], retflag


def eclipse_kind(retflag: int, solar: bool) -> str:
    if solar:
        if retflag & swe.ECL_TOTAL:
            return "total"
        if retflag & swe.ECL_ANNULAR_TOTAL:
            return "hybrid"
        if retflag & swe.ECL_ANNULAR:
            return "annular"
        return "partial"
    if retflag & swe.ECL_TOTAL:
        return "total"
    if retflag & swe.ECL_PARTIAL:
        return "partial"
    return "penumbral"
