"""Transit scanner: finds every significant astrological event in a time window,
first for the sky as a whole (ingresses, stations, eclipses ...) and then
against a specific natal chart (contacts to natal points, Sade Sati, Dasha
changes, Dasha–transit synchronisation ...).

Design
------
Instead of checking "is something happening right now?" on each run (which can
miss short events between runs), the scanner **solves for the exact time** of
each event inside a look-ahead window by sampling and bisection. Each event
carries ``exact_utc`` and an ``alert_utc`` (exact time minus a lead time), so the
worker can send it once, at the right moment, and dedupe on a stable key.
"""
from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone

from . import ephemeris as eph
from .constants import (
    GRAHA_DRISHTI, JUPITER, KETU, MARS, MERCURY, MOON, NAKSHATRA_SPAN, NAKSHATRAS, PLANETS,
    RAHU, SATURN, SEVEN_PLANETS, SIGN_LORDS, SIGNS, SUN, VENUS, KAKSHYA_SPAN, LAGNA,
)
from .jyotish_core import (
    active_dasha, angular_distance, combustion_orb, dasha_changes_between, fmt_lon,
    house_from, kakshya, kakshya_has_bindu, nakshatra_info, navamsa_sign, dasamsa_sign,
    norm, sign_of, signed_diff,
)

SLOW = {JUPITER, SATURN, RAHU, KETU}
TRANSITING = [SUN, MARS, MERCURY, VENUS, JUPITER, SATURN, RAHU, KETU]  # Moon is too fast for alerts
SAMPLE_STEP = {MOON: 0.25, SUN: 1.0, MERCURY: 0.5, VENUS: 0.5, MARS: 1.0, JUPITER: 2.0, SATURN: 2.0, RAHU: 0.5, KETU: 0.5}
CONJ_ORB = 1.5      # degrees, spec: <= 1°30'
ASPECT_ORB = 2.0    # degrees, spec: <= 2°
ECLIPSE_ORB = 5.0
LUNATION_ORB = 5.0
STATION_PLANETS = [MERCURY, VENUS, MARS, JUPITER, SATURN]
WAR_PLANETS = [MARS, MERCURY, JUPITER, VENUS, SATURN]

# Gochara (transit from natal Moon) favourable houses, Phaladeepika.
GOCHARA_GOOD = {
    SUN: {3, 6, 10, 11}, MOON: {1, 3, 6, 7, 10, 11}, MARS: {3, 6, 11},
    MERCURY: {2, 4, 6, 8, 10, 11}, JUPITER: {2, 5, 7, 9, 11},
    VENUS: {1, 2, 3, 4, 5, 8, 9, 11, 12}, SATURN: {3, 6, 11}, RAHU: {3, 6, 11}, KETU: {3, 6, 11},
}
# Gandanta zones: last pada of water signs + first pada of the following fire sign.
GANDANTA_JUNCTIONS = [120.0, 240.0, 0.0]  # Cancer/Leo, Scorpio/Sag, Pisces/Aries
GANDANTA_HALF = 360.0 / 108.0  # one pada = 3°20'


@dataclass
class Event:
    type: str
    planet: str
    target: str
    exact_utc: str
    alert_utc: str
    severity: int
    title: str
    summary: str
    details: dict = field(default_factory=dict)
    tags: list = field(default_factory=list)

    @property
    def base_key(self) -> str:
        return f"{self.type}|{self.planet}|{self.target}"

    @property
    def exact_dt(self) -> datetime:
        return datetime.fromisoformat(self.exact_utc)

    @property
    def alert_dt(self) -> datetime:
        return datetime.fromisoformat(self.alert_utc)

    def event_id(self) -> str:
        return hashlib.sha1(f"{self.base_key}|{self.exact_utc[:13]}".encode()).hexdigest()[:16]

    def to_dict(self) -> dict:
        d = asdict(self)
        d["key"] = self.base_key
        d["id"] = self.event_id()
        return d


def _iso(jd: float) -> str:
    return eph.datetime_from_jd(jd).isoformat()


def _clamp(x: int) -> int:
    return max(1, min(10, x))


# --- numeric root finding ---------------------------------------------------------

def _bisect(f, a: float, b: float, fa: float, tol: float = 1e-5) -> float:
    for _ in range(60):
        m = (a + b) / 2
        fm = f(m)
        if (fa < 0) == (fm < 0):
            a, fa = m, fm
        else:
            b = m
        if b - a < tol:
            break
    return (a + b) / 2


def find_roots(f, j0: float, j1: float, step: float, wrap_guard: float | None = 90.0) -> list[float]:
    """Times in [j0, j1] where f changes sign. `wrap_guard` ignores sign flips
    caused by ±180° wrap-around of an angular difference."""
    roots = []
    t = j0
    ft = f(t)
    while t < j1:
        t2 = min(t + step, j1)
        f2 = f(t2)
        if (ft < 0) != (f2 < 0) and ft != 0:
            if wrap_guard is None or (abs(ft) < wrap_guard and abs(f2) < wrap_guard):
                roots.append(_bisect(f, t, t2, ft))
        elif ft == 0:
            roots.append(t)
        t, ft = t2, f2
    return roots


class Sky:
    """All user-independent computations for one scan window."""

    def __init__(self, start: datetime, end: datetime, ayanamsa: str = eph.DEFAULT_AYANAMSA):
        self.start, self.end = start, end
        self.j0 = eph.jd_from_datetime(start)
        self.j1 = eph.jd_from_datetime(end)
        self.ay = ayanamsa
        self._cache: dict = {}

    # positions
    def lon(self, jd: float, p: str) -> float:
        return eph.position(jd, p, self.ay)[0]

    def spd(self, jd: float, p: str) -> float:
        return eph.position(jd, p, self.ay)[2]

    def lat(self, jd: float, p: str) -> float:
        return eph.position(jd, p, self.ay)[1]

    def crossings(self, p: str, target: float, j0: float | None = None, j1: float | None = None) -> list[float]:
        """Exact times planet p crosses sidereal longitude `target` (either direction)."""
        j0 = self.j0 if j0 is None else j0
        j1 = self.j1 if j1 is None else j1
        return find_roots(lambda t: signed_diff(self.lon(t, p), target), j0, j1, SAMPLE_STEP[p])

    def orb_window(self, p: str, target: float, jd_exact: float, orb: float, max_days: float = 400) -> tuple[float, float]:
        """Return (enter, leave) times bracketing jd_exact within which |p - target| <= orb."""
        f = lambda t: angular_distance(self.lon(t, p), target) - orb  # noqa: E731
        step = SAMPLE_STEP[p]

        def walk(direction: int) -> float:
            t = jd_exact
            for _ in range(int(max_days / step)):
                t2 = t + direction * step
                if f(t2) > 0:
                    return _bisect(f, t, t2, f(t))
                t = t2
            return t

        return walk(-1), walk(+1)

    # --- sky events ---------------------------------------------------------------
    def sign_ingresses(self) -> list[dict]:
        if "ingress" in self._cache:
            return self._cache["ingress"]
        out = []
        for p in TRANSITING:
            for s in range(12):
                for jd in self.crossings(p, s * 30.0):
                    back = self._moving_back(jd, p)
                    out.append({"planet": p, "jd": jd, "boundary": s,
                                "to_sign": (s - 1) % 12 if back else s,
                                "direction": "retrograde" if back else "direct"})
        out = _debounce(out, key=lambda e: (e["planet"], e["boundary"]), days=20)
        self._cache["ingress"] = out
        return out

    def _moving_back(self, jd: float, p: str) -> bool:
        return self.spd(jd, p) < 0

    def nakshatra_ingresses(self, planets) -> list[dict]:
        out = []
        for p in planets:
            for n in range(27):
                for jd in self.crossings(p, n * NAKSHATRA_SPAN):
                    back = self._moving_back(jd, p)
                    idx = (n - 1) % 27 if back else n
                    out.append({"planet": p, "jd": jd, "boundary": n, "nakshatra": idx, "direction": "retrograde" if back else "direct"})
        return _debounce(out, key=lambda e: (e["planet"], e["boundary"]), days=20)

    def gandanta_entries(self) -> list[dict]:
        """Planet entering a Gandanta zone (from either side)."""
        out = []
        for p in TRANSITING:
            for j in GANDANTA_JUNCTIONS:
                for edge, side in ((norm(j - GANDANTA_HALF), "water"), (norm(j + GANDANTA_HALF), "fire")):
                    for jd in self.crossings(p, edge):
                        back = self._moving_back(jd, p)
                        entering = (side == "water" and not back) or (side == "fire" and back)
                        if entering:
                            out.append({"planet": p, "jd": jd, "junction": j})
        return _debounce(out, key=lambda e: (e["planet"], e["junction"]), days=20)

    def stations(self) -> list[dict]:
        if "stations" in self._cache:
            return self._cache["stations"]
        out = []
        for p in STATION_PLANETS:
            for jd in find_roots(lambda t: self.spd(t, p), self.j0, self.j1, 1.0, wrap_guard=None):
                before = self.spd(jd - 0.5, p)
                kind = "retrograde" if before > 0 else "direct"
                out.append({"planet": p, "jd": jd, "kind": kind, "longitude": self.lon(jd, p)})
        self._cache["stations"] = out
        return out

    def combustion_changes(self) -> list[dict]:
        out = []
        for p in [MARS, MERCURY, JUPITER, VENUS, SATURN]:
            def f(t, p=p):
                retro = self.spd(t, p) < 0
                return angular_distance(self.lon(t, p), self.lon(t, SUN)) - combustion_orb(p, retro)
            for jd in find_roots(f, self.j0, self.j1, 0.5, wrap_guard=None):
                entering = f(jd - 0.25) > 0
                out.append({"planet": p, "jd": jd, "kind": "enters" if entering else "exits"})
        return out

    def planetary_wars(self) -> list[dict]:
        out = []
        for i, a in enumerate(WAR_PLANETS):
            for b in WAR_PLANETS[i + 1:]:
                f = lambda t, a=a, b=b: signed_diff(self.lon(t, a), self.lon(t, b))  # noqa: E731
                for jd in find_roots(f, self.j0, self.j1, 0.5):
                    lat_a, lat_b = self.lat(jd, a), self.lat(jd, b)
                    sep = abs(lat_a - lat_b)
                    winner = a if lat_a > lat_b else b  # northern-most planet wins (Surya Siddhanta)
                    out.append({"planets": (a, b), "jd": jd, "longitude": self.lon(jd, a),
                                "latitude_separation": sep, "winner": winner,
                                "loser": b if winner == a else a})
        return out

    def lunations(self) -> list[dict]:
        out = []
        for target, kind in ((0.0, "Amavasya (New Moon)"), (180.0, "Purnima (Full Moon)")):
            f = lambda t, target=target: signed_diff(self.lon(t, MOON) - self.lon(t, SUN), target)  # noqa: E731
            for jd in find_roots(f, self.j0, self.j1, 0.25):
                out.append({"jd": jd, "kind": kind, "moon_longitude": self.lon(jd, MOON), "sun_longitude": self.lon(jd, SUN)})
        return out

    def eclipses(self) -> list[dict]:
        if "eclipses" in self._cache:
            return self._cache["eclipses"]
        out = []
        for solar in (True, False):
            t = self.j0
            while True:
                jd, flags = (eph.next_solar_eclipse(t) if solar else eph.next_lunar_eclipse(t))
                if jd > self.j1:
                    break
                kind = eph.eclipse_kind(flags, solar)
                point = self.lon(jd, SUN if solar else MOON)
                out.append({"jd": jd, "solar": solar, "kind": kind, "longitude": point,
                            "name": ("Surya Grahan" if solar else "Chandra Grahan") + f" ({kind} {'solar' if solar else 'lunar'} eclipse)"})
                t = jd + 1
        self._cache["eclipses"] = out
        return out

    def kakshya_changes(self, planets=(SATURN, JUPITER)) -> list[dict]:
        out = []
        for p in planets:
            for k in range(96):
                for jd in self.crossings(p, k * KAKSHYA_SPAN):
                    back = self._moving_back(jd, p)
                    lon = self.lon(jd + (-0.01 if back else 0.01), p)
                    out.append({"planet": p, "jd": jd, "boundary": k, "longitude": lon})
        return _debounce(out, key=lambda e: (e["planet"], e["boundary"]), days=10)

    def snapshot(self, jd: float | None = None) -> dict:
        jd = self.j0 if jd is None else jd
        return {p: {"longitude": self.lon(jd, p), "speed": self.spd(jd, p)} for p in PLANETS}


def _debounce(items: list[dict], key, days: float) -> list[dict]:
    """Collapse repeated crossings of the same boundary within `days` (true-node
    wobble, Moshier jitter) to the *last* one, which is the definitive ingress."""
    items = sorted(items, key=lambda e: e["jd"])
    out: list[dict] = []
    last_by_key: dict = {}
    for e in items:
        k = key(e)
        prev = last_by_key.get(k)
        if prev is not None and e["jd"] - prev["jd"] < days:
            out.remove(prev)
        out.append(e)
        last_by_key[k] = e
    return out


# --- natal context helpers ---------------------------------------------------------

def natal_points(natal: dict) -> dict[str, float]:
    pts = {p: natal["planets"][p]["longitude"] for p in PLANETS}
    pts[LAGNA] = natal["lagna"]["longitude"]
    return pts


def sade_sati_status(natal: dict, saturn_sign: int) -> dict | None:
    h = house_from(saturn_sign, natal["moon_sign_index"])
    phases = {
        12: ("Sade Sati – rising phase (1 of 3)", 7),
        1: ("Sade Sati – peak phase over the natal Moon (2 of 3)", 8),
        2: ("Sade Sati – setting phase (3 of 3)", 7),
        4: ("Kantaka / Ardhashtama Shani (Saturn 4th from Moon)", 6),
        8: ("Ashtama Shani (Saturn 8th from Moon)", 7),
    }
    if h in phases:
        name, sev = phases[h]
        return {"house_from_moon": h, "phase": name, "severity": sev}
    return None


def chart_context(natal: dict, planet: str, lon: float) -> dict:
    """How a transit position maps onto the natal chart."""
    s = sign_of(lon)
    av = natal["ashtakavarga"]
    ctx = {
        "position": fmt_lon(lon),
        "sign": SIGNS[s],
        "nakshatra": nakshatra_info(lon)["name"],
        "pada": nakshatra_info(lon)["pada"],
        "house_from_lagna": house_from(s, natal["lagna"]["sign_index"]),
        "house_from_moon": house_from(s, natal["moon_sign_index"]),
        "d9_house": house_from(navamsa_sign(lon), natal["lagna"]["d9_sign_index"]),
        "d10_house": house_from(dasamsa_sign(lon), natal["lagna"]["d10_sign_index"]),
        "sav": av["sav"][s],
        "sign_lord": SIGN_LORDS[s],
    }
    if planet in av["bav"]:
        ctx["bav"] = av["bav"][planet][s]
        k = kakshya(lon)
        ctx["kakshya"] = {"lord": k["lord"], "index": k["index"] + 1,
                          "has_bindu": kakshya_has_bindu(planet, lon, av["prastara"])}
    if planet in GOCHARA_GOOD:
        ctx["gochara_from_moon"] = "favourable" if ctx["house_from_moon"] in GOCHARA_GOOD[planet] else "challenging"
    return ctx


def sav_note(sav: int) -> str:
    if sav >= 30:
        return "strong house (SAV ≥ 30): transits here tend to deliver"
    if sav >= 28:
        return "above-average house (SAV 28–29)"
    if sav >= 25:
        return "average house (SAV 25–27)"
    return "weak house (SAV < 25): transits here strain the area"


def bav_note(bav: int) -> str:
    if bav >= 5:
        return f"{bav}/8 bindus – very supportive"
    if bav == 4:
        return "4/8 bindus – neutral"
    return f"{bav}/8 bindus – weak, results come with friction"


# --- the per-user scanner ---------------------------------------------------------

LEAD = {  # alert lead times
    "slow_ingress": timedelta(days=7), "ingress": timedelta(hours=24), "station": timedelta(hours=48),
    "eclipse": timedelta(days=7), "md": timedelta(days=14), "ad": timedelta(days=7), "pd": timedelta(hours=24),
    "contact_slow": timedelta(days=5), "contact": timedelta(hours=24), "lunation": timedelta(hours=24),
}

BASE_CONTACT_SEVERITY = {SATURN: 7, JUPITER: 6, RAHU: 6, KETU: 6, MARS: 5, SUN: 4, MERCURY: 3, VENUS: 3}
RETURN_NAMES = {SATURN: "Saturn Return", JUPITER: "Jupiter Return", RAHU: "Nodal Return", KETU: "Nodal Return (Ketu)"}


def _dasha_lords(natal: dict, when: datetime) -> dict:
    ad = active_dasha(natal["dashas"], when)
    return {"md": ad.get("mahadasha", {}).get("lord"), "ad": ad.get("antardasha", {}).get("lord"),
            "pd": ad.get("pratyantardasha", {}).get("lord")}


def _dasha_sync(natal: dict, when: datetime, planets_involved: set[str], houses_activated: set[int]) -> tuple[int, list[str], list[str]]:
    """Severity boost + tags + explanation for Dasha–transit synchronisation."""
    lords = _dasha_lords(natal, when)
    boost, tags, notes = 0, [], []
    fn = natal["functional_nature"]
    for level, bonus in (("md", 2), ("ad", 1)):
        lord = lords[level]
        if not lord:
            continue
        if lord in planets_involved:
            boost += bonus
            tags.append(f"dasha_sync_{level}")
            notes.append(f"involves the running {level.upper()} lord {lord}")
        owned = set(fn.get(lord, {}).get("houses_owned", []))
        if owned & houses_activated:
            boost += 1
            tags.append(f"dasha_house_{level}")
            notes.append(f"activates house(s) {sorted(owned & houses_activated)} ruled by {level.upper()} lord {lord}")
    if boost:
        tags.append("dasha_sync")
    return min(boost, 3), tags, notes


def scan_user(natal: dict, sky: Sky, user_id: str | None = None) -> list[Event]:
    events: list[Event] = []
    pts = natal_points(natal)
    moon_nak = natal["planets"][MOON]["nakshatra"]["index"]
    fn = natal["functional_nature"]

    def mk(type_, planet, target, jd, lead, severity, title, summary, details=None, tags=None, involved=(), houses=()):
        when = eph.datetime_from_jd(jd)
        boost, sync_tags, notes = _dasha_sync(natal, when, set(involved) | {planet}, set(houses))
        details = dict(details or {})
        if notes:
            details["dasha_sync"] = notes
        details["active_dasha"] = _dasha_lords(natal, when)
        events.append(Event(
            type=type_, planet=planet, target=target, exact_utc=when.isoformat(),
            alert_utc=(when - lead).isoformat(), severity=_clamp(severity + boost),
            title=title, summary=summary, details=details, tags=list(tags or []) + sync_tags,
        ))

    # 1. Sign ingresses (+ Sade Sati / Ashtama / Kantaka Shani)
    for ing in sky.sign_ingresses():
        p, jd, s = ing["planet"], ing["jd"], ing["to_sign"]
        lon = norm(s * 30 + (0.001 if ing["direction"] == "direct" else 29.999))
        ctx = chart_context(natal, p, lon)
        base = 7 if p in SLOW else (4 if p == MARS else 3)
        sev = base
        tags = ["ingress"]
        if ctx["sav"] >= 30 or ctx["sav"] < 25:
            sev += 1
        title = f"{p} enters {SIGNS[s]} – your {ordinal(ctx['house_from_lagna'])} house"
        if ing["direction"] == "retrograde" and p not in (RAHU, KETU):
            title += " (retrograde re-entry)"
        summary = (f"{p} moves into {SIGNS[s]} ({ordinal(ctx['house_from_lagna'])} from Lagna, "
                   f"{ordinal(ctx['house_from_moon'])} from Moon). SAV {ctx['sav']} – {sav_note(ctx['sav'])}.")
        if "bav" in ctx:
            summary += f" {p}'s own BAV here: {bav_note(ctx['bav'])}."
        details = {"context": ctx, "direction": ing["direction"]}
        if p == SATURN:
            ss = sade_sati_status(natal, s)
            if ss:
                details["sade_sati"] = ss
                sev = max(sev, ss["severity"])
                tags.append("sade_sati" if ss["house_from_moon"] in (12, 1, 2) else "shani_dosha_transit")
                title += f" · {ss['phase']}"
            prev_ss = sade_sati_status(natal, (s - 1) % 12 if ing["direction"] == "direct" else (s + 1) % 12)
            if not ss and prev_ss and prev_ss["house_from_moon"] == 2:
                details["sade_sati"] = {"phase": "Sade Sati ends"}
                tags.append("sade_sati_end")
                title += " · Sade Sati ends"
                sev = max(sev, 7)
        lead = LEAD["slow_ingress"] if p in SLOW else LEAD["ingress"]
        mk("ingress", p, SIGNS[s], jd, lead, sev, title, summary, details, tags,
           houses={ctx["house_from_lagna"]})

    # 2. Nakshatra ingresses (slow movers always; any planet into the Janma Nakshatra)
    for ni in sky.nakshatra_ingresses(TRANSITING):
        p, jd, idx = ni["planet"], ni["jd"], ni["nakshatra"]
        janma = idx == moon_nak
        if p not in SLOW and not janma:
            continue
        lon = idx * NAKSHATRA_SPAN + (0.001 if ni["direction"] == "direct" else NAKSHATRA_SPAN - 0.001)
        ctx = chart_context(natal, p, lon)
        sev = (5 if p in SLOW else 3) + (2 if janma else 0)
        title = f"{p} enters {NAKSHATRAS[idx]} nakshatra" + (" – your Janma (birth) Nakshatra" if janma else "")
        summary = f"{p} moves into {NAKSHATRAS[idx]} (lord {nakshatra_info(lon)['lord']}), {ordinal(ctx['house_from_lagna'])} house."
        mk("nakshatra_ingress", p, NAKSHATRAS[idx], jd, LEAD["ingress"], sev, title, summary,
           {"context": ctx, "janma_nakshatra": janma}, ["nakshatra"], involved={nakshatra_info(lon)["lord"]},
           houses={ctx["house_from_lagna"]})

    # 3. Gandanta
    for g in sky.gandanta_entries():
        p, jd = g["planet"], g["jd"]
        lon = sky.lon(jd + 0.01, p)
        ctx = chart_context(natal, p, lon)
        sev = 5 if p in SLOW else 3
        names = {120.0: "Cancer–Leo (Ashlesha–Magha)", 240.0: "Scorpio–Sagittarius (Jyeshtha–Mula)", 0.0: "Pisces–Aries (Revati–Ashwini)"}
        mk("gandanta", p, names[g["junction"]], jd, LEAD["ingress"], sev,
           f"{p} enters Gandanta at the {names[g['junction']]} junction",
           f"{p} crosses the karmic water–fire knot; its significations ({ordinal(ctx['house_from_lagna'])} house) become unstable until it clears 3°20' past the junction.",
           {"context": ctx}, ["gandanta"], houses={ctx["house_from_lagna"]})

    # 4. Stations
    for st in sky.stations():
        p, jd, lon = st["planet"], st["jd"], st["longitude"]
        ctx = chart_context(natal, p, lon)
        near = [(k, angular_distance(lon, v)) for k, v in pts.items() if angular_distance(lon, v) <= 3.0]
        sev = (6 if p in (JUPITER, SATURN) else 5) + (2 if near else 0)
        stall = f" stalling on natal {', '.join(f'{k} ({d:.1f}°)' for k, d in near)}" if near else ""
        mk("station", p, st["kind"], jd, LEAD["station"], sev,
           f"{p} stations {st['kind']} at {fmt_lon(lon)} in your {ordinal(ctx['house_from_lagna'])} house{stall}",
           f"{p} appears to stand still ({'Vakri' if st['kind'] == 'retrograde' else 'Margi'}) at {fmt_lon(lon)}; the affairs of the {ordinal(ctx['house_from_lagna'])} house intensify and are reviewed.",
           {"context": ctx, "near_natal_points": [k for k, _ in near]}, ["station"],
           involved={k for k, _ in near if k != LAGNA}, houses={ctx["house_from_lagna"]})

    # 5. Combustion
    for c in sky.combustion_changes():
        p, jd = c["planet"], c["jd"]
        lon = sky.lon(jd, p)
        ctx = chart_context(natal, p, lon)
        important = fn.get(p, {}).get("nature") in ("Yogakaraka",) or 1 in fn.get(p, {}).get("houses_owned", [])
        sev = 3 + (2 if important else 0)
        mk("combustion", p, c["kind"], jd, LEAD["ingress"], sev,
           f"{p} {c['kind']} combustion (Asta) near the Sun",
           f"{p} {'loses' if c['kind'] == 'enters' else 'regains'} visible strength; matters of houses {fn.get(p, {}).get('houses_owned', [])} it rules {'go quiet or get overshadowed' if c['kind'] == 'enters' else 'recover voice'}.",
           {"context": ctx, "houses_ruled": fn.get(p, {}).get("houses_owned", [])}, ["combustion"],
           houses=set(fn.get(p, {}).get("houses_owned", [])))

    # 6. Graha Yuddha
    for w in sky.planetary_wars():
        a, b = w["planets"]
        if w["latitude_separation"] > 1.0:
            continue  # longitude conjunction but not a true "war" (> 1° apart in latitude)
        ctx = chart_context(natal, a, w["longitude"])
        mk("graha_yuddha", a, b, w["jd"], LEAD["ingress"], 4,
           f"Graha Yuddha: {a} and {b} at war in your {ordinal(ctx['house_from_lagna'])} house – {w['winner']} wins",
           f"{a} and {b} meet within 1° in {ctx['sign']}. The loser ({w['loser']}) has its significations suppressed for a few days.",
           {"context": ctx, "winner": w["winner"], "loser": w["loser"]}, ["graha_yuddha"],
           involved={a, b}, houses={ctx["house_from_lagna"]})

    # 7. Eclipses (always reported; severity rises when close to natal points)
    for e in sky.eclipses():
        lon = e["longitude"]
        ctx = chart_context(natal, MOON, lon)
        hits = [(k, angular_distance(lon, v)) for k, v in pts.items() if angular_distance(lon, v) <= ECLIPSE_ORB]
        axis = angular_distance(lon, pts[LAGNA]) <= ECLIPSE_ORB or angular_distance(lon, norm(pts[LAGNA] + 180)) <= ECLIPSE_ORB
        sev = 5 + (3 if hits or axis else 0)
        hit_txt = ", ".join(f"natal {k} ({d:.1f}°)" for k, d in hits) or "no natal point within 5°"
        mk("eclipse", SUN if e["solar"] else MOON, e["kind"], e["jd"], LEAD["eclipse"], sev,
           f"{e['name']} at {fmt_lon(lon)} – your {ordinal(ctx['house_from_lagna'])} house",
           f"Eclipse in {ctx['sign']} ({ctx['nakshatra']}); contacts: {hit_txt}{'; falls on the Lagna–7th axis' if axis else ''}.",
           {"context": ctx, "natal_hits": [k for k, _ in hits], "on_lagna_axis": axis}, ["eclipse"],
           involved={k for k, _ in hits if k != LAGNA}, houses={ctx["house_from_lagna"]})

    # 8. Lunations close to natal points
    for lu in sky.lunations():
        lon = lu["moon_longitude"]
        hits = [(k, angular_distance(lon, v)) for k, v in pts.items() if angular_distance(lon, v) <= LUNATION_ORB]
        if lu["kind"].startswith("Purnima"):
            # full moon: the Sun's point matters too
            hits += [(k, angular_distance(lu["sun_longitude"], v)) for k, v in pts.items()
                     if angular_distance(lu["sun_longitude"], v) <= LUNATION_ORB]
        if not hits:
            continue
        ctx = chart_context(natal, MOON, lon)
        sev = 4 + (1 if any(k in (MOON, LAGNA, SUN) for k, _ in hits) else 0)
        mk("lunation", MOON, lu["kind"], lu["jd"], LEAD["lunation"], sev,
           f"{lu['kind']} at {fmt_lon(lon)} on natal {', '.join(k for k, _ in hits)}",
           f"The {lu['kind']} in {ctx['sign']} activates your {ordinal(ctx['house_from_lagna'])} house and natal {', '.join(k for k, _ in hits)}.",
           {"context": ctx, "natal_hits": [k for k, _ in hits]}, ["lunation"],
           involved={k for k, _ in hits if k != LAGNA}, houses={ctx["house_from_lagna"]})

    # 9. Exact contacts to natal points: conjunctions, returns, oppositions, special aspects
    for p in TRANSITING:
        aspects = {1}
        if p in (MARS, JUPITER, SATURN, RAHU, KETU):
            aspects |= set(GRAHA_DRISHTI[p])
        for n in sorted(aspects):
            angle = (n - 1) * 30.0
            orb = CONJ_ORB if n in (1, 7) else ASPECT_ORB
            for target, tlon in pts.items():
                if p in (RAHU, KETU) and target in (RAHU, KETU) and n != 1:
                    continue
                if p == KETU and n != 1:
                    continue  # Ketu's aspects mirror Rahu's; avoid duplicate alerts
                needed = norm(tlon - angle)
                for jd in sky.crossings(p, needed):
                    lon = sky.lon(jd, p)
                    ctx = chart_context(natal, p, lon)
                    enter, leave = sky.orb_window(p, needed, jd, orb, max_days=200 if p in SLOW else 40)
                    sev = BASE_CONTACT_SEVERITY[p] + (1 if target in (MOON, LAGNA, SUN) else 0)
                    if n not in (1, 7):
                        sev -= 1
                    if p == target and n == 1:
                        kind = RETURN_NAMES.get(p, f"{p} return")
                        sev += 1 if p in SLOW else 0
                    elif {p, target} == {RAHU, KETU} and n == 1:
                        kind = "Nodal Half-Return"
                    elif n == 1:
                        kind = f"{p} conjunct natal {target}"
                    elif n == 7:
                        kind = f"{p} opposes natal {target}" + (" (Saturn opposition)" if p == target == SATURN else "")
                    else:
                        kind = f"{p} casts its {ordinal(n)} aspect on natal {target}"
                    t_house = (natal["planets"][target]["house"] if target != LAGNA else 1)
                    lead = LEAD["contact_slow"] if p in SLOW else LEAD["contact"]
                    ex = eph.datetime_from_jd(jd)
                    en = eph.datetime_from_jd(enter)
                    if p in SLOW:
                        lead = max(min(ex - en, lead), timedelta(hours=24))
                    target_fn = fn.get(target, {})
                    mk("aspect" if n != 1 else ("return" if p == target else "conjunction"), p,
                       f"{target}@{n}", jd, lead, sev, kind + f" ({fmt_lon(tlon)})",
                       f"Transiting {p} at {fmt_lon(lon)} makes an exact {('conjunction' if n == 1 else f'{ordinal(n)}-house aspect')} to natal {target} "
                       f"({ordinal(t_house)} house{', rules ' + str(target_fn.get('houses_owned')) if target_fn else ''}). In orb (≤{orb}°) from {en.date()} to {eph.datetime_from_jd(leave).date()}.",
                       {"context": ctx, "aspect_house": n, "natal_target": target, "natal_target_longitude": round(tlon, 4),
                        "orb_window": {"enter": en.isoformat(), "exact": ex.isoformat(), "leave": eph.datetime_from_jd(leave).isoformat()},
                        "target_functional_nature": target_fn},
                       ["contact", "return" if p == target and n == 1 else ("conjunction" if n == 1 else "aspect")],
                       involved={target} if target != LAGNA else set(), houses={t_house, ctx["house_from_lagna"]})

    # 10. Kakshya shifts for Saturn & Jupiter (Ashtakavarga fine timing)
    for kc in sky.kakshya_changes():
        p, jd, lon = kc["planet"], kc["jd"], kc["longitude"]
        ctx = chart_context(natal, p, lon)
        hb = ctx["kakshya"]["has_bindu"]
        sev = 4 if (p == SATURN and not hb) or (p == JUPITER and hb) else 3
        mk("kakshya", p, f"{ctx['sign']}-{ctx['kakshya']['index']}", jd, LEAD["ingress"], sev,
           f"{p} enters the {ctx['kakshya']['lord']} Kakshya of {ctx['sign']} – {'bindu present (supportive window)' if hb else 'no bindu (friction window)'}",
           f"For the next ~{'110' if p == SATURN else '45'} days {p} occupies the {ctx['kakshya']['lord']} Kakshya ({ctx['kakshya']['index']}/8) of your {ordinal(ctx['house_from_lagna'])} house; "
           f"{ctx['kakshya']['lord']} {'contributed' if hb else 'did not contribute'} a bindu to {p}'s Ashtakavarga here.",
           {"context": ctx}, ["kakshya"], houses={ctx["house_from_lagna"]})

    # 11. Dasha changes
    for ch in dasha_changes_between(natal["dashas"], sky.start, sky.end):
        lvl = {1: "Mahadasha", 2: "Antardasha", 3: "Pratyantardasha"}[ch["level"]]
        lead = {1: LEAD["md"], 2: LEAD["ad"], 3: LEAD["pd"]}[ch["level"]]
        sev = {1: 9, 2: 7, 3: 3}[ch["level"]]
        lord = ch["lord"]
        chain = "/".join(ch["parents"] + [lord])
        nat = natal["planets"][lord]
        start = datetime.fromisoformat(ch["start"])
        events.append(Event(
            type="dasha_change", planet=lord, target=lvl, exact_utc=start.isoformat(),
            alert_utc=(start - lead).isoformat(), severity=sev,
            title=f"{lvl} of {lord} begins ({chain})",
            summary=(f"The {lvl.lower()} of {lord} runs until {ch['end'][:10]}. Natal {lord}: {nat['formatted']}, "
                     f"{ordinal(nat['house'])} house, {nat['dignity']}, rules {fn.get(lord, {}).get('houses_owned', 'n/a')} "
                     f"({fn.get(lord, {}).get('nature', 'shadow planet – results follow its dispositor')})."),
            details={"level": lvl, "chain": chain, "start": ch["start"], "end": ch["end"],
                     "natal_lord": {k: nat[k] for k in ("formatted", "house", "dignity", "d9_sign", "d10_sign", "nakshatra")},
                     "functional_nature": fn.get(lord)},
            tags=["dasha"],
        ))

    events.sort(key=lambda e: (e.exact_utc, -e.severity))
    return events


def ordinal(n: int) -> str:
    return f"{n}{'tsnrhtdd'[(n // 10 % 10 != 1) * (n % 10 < 4) * n % 10::4]}"


def current_transits(natal: dict, when: datetime | None = None, ayanamsa: str | None = None) -> dict:
    """Live snapshot of the sky mapped onto the chart (for the welcome dossier and UI)."""
    when = when or datetime.now(timezone.utc)
    ay = ayanamsa or natal.get("ayanamsa", eph.DEFAULT_AYANAMSA)
    jd = eph.jd_from_datetime(when)
    rows = {}
    for p in PLANETS:
        lon, _, spd = eph.position(jd, p, ay)
        ctx = chart_context(natal, p, lon)
        ctx["retrograde"] = spd < 0 if p not in (RAHU, KETU) else True
        ctx["longitude"] = round(lon, 4)
        rows[p] = ctx
    saturn_sign = sign_of(rows[SATURN]["longitude"])
    return {
        "as_of": when.isoformat(),
        "planets": rows,
        "sade_sati": sade_sati_status(natal, saturn_sign),
        "active_dasha": active_dasha(natal["dashas"], when),
    }


def filter_due(events: list[Event], now: datetime, horizon: timedelta, min_severity: int,
               stale_after: timedelta = timedelta(hours=36)) -> list[Event]:
    """Events whose alert time has arrived (by now + horizon) and that are not stale."""
    return [
        e for e in events
        if e.severity >= min_severity and e.alert_dt <= now + horizon and e.exact_dt >= now - stale_after
    ]


SEVEN = SEVEN_PLANETS  # re-export for convenience
