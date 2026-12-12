"""Krishnamurti Paddhati (KP).

Conventions (K.S. Krishnamurti, KP Readers I-VI):

* Ayanamsa: Krishnamurti (Swiss Ephemeris SIDM_KRISHNAMURTI).
* Houses: Placidus. A cusp is the *start* of its house; a planet belongs to the
  house whose cusp it has passed. A house is owned by the lord of the sign on
  its cusp.
* Every nakshatra (13°20') is split into 9 subs in Vimshottari proportion
  (years x 6'40"), starting with the nakshatra lord; each sub again into 9
  sub-subs. 243 subs; the 6 that straddle a sign boundary are split, giving the
  249 segments used for horary numbers.
* A planet signifies, strongest first: (1) houses occupied by its star lord,
  (2) the house it occupies, (3) houses owned by its star lord, (4) houses it
  owns. Rahu and Ketu also act as agents of their sign lord and of planets
  conjoined with them.
* The sub lord of a cusp (CSL) decides whether that house's matters fructify:
  its star lord shows what it brings, its own sub lord confirms or spoils
  (the "4-step" reading).
* Ruling planets at the moment of judgment: day lord, Moon's sign/star/sub
  lords and Lagna's sign/star/sub lords; Rahu/Ketu join when conjoined with or
  placed in the sign of a ruling planet.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from fractions import Fraction
from functools import lru_cache

import swisseph as swe

from . import ephemeris as eph
from .constants import (
    DASHA_ORDER, DASHA_YEARS, KETU, MOON, NAKSHATRA_LORDS, NAKSHATRAS, PLANETS, RAHU, SIGN_LORDS, SIGNS, SUN,
)

KP_AYANAMSA = "krishnamurti"
NAK = Fraction(40, 3)            # 13°20'
WEEKDAY_LORDS = ["Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", SUN]  # Monday=0 (Python weekday)
LEVEL_WEIGHT = {1: 4, 2: 3, 3: 2, 4: 1, "agent": 2, "star_agent": 3}
LEVEL_TEXT = {1: "its star lord occupies", 2: "it occupies", 3: "its star lord owns", 4: "it owns",
              "agent": "as agent (node) of", "star_agent": "its node star lord acts for"}


# --- sub tables ----------------------------------------------------------------------------

@lru_cache(maxsize=1)
def sub_table() -> list[tuple[Fraction, Fraction, str, str]]:
    """243 subs: (start, end, star_lord, sub_lord) in exact degrees."""
    out = []
    for n in range(27):
        star = NAKSHATRA_LORDS[n]
        t = NAK * n
        i0 = DASHA_ORDER.index(star)
        for k in range(9):
            sub = DASHA_ORDER[(i0 + k) % 9]
            width = NAK * DASHA_YEARS[sub] / 120
            out.append((t, t + width, star, sub))
            t += width
    return out


@lru_cache(maxsize=1)
def horary_table() -> list[dict]:
    """The 249 KP horary segments, numbered from 0° Aries."""
    out = []
    for start, end, star, sub in sub_table():
        cuts = [start]
        b = (start // 30 + 1) * 30
        if start < b < end:
            cuts.append(b)
        cuts.append(end)
        for a, z in zip(cuts, cuts[1:]):
            out.append({"number": len(out) + 1, "start": float(a), "end": float(z), "sign": SIGNS[int(a // 30) % 12],
                        "sign_lord": SIGN_LORDS[int(a // 30) % 12], "star_lord": star, "sub_lord": sub})
    assert len(out) == 249, len(out)
    return out


def _sub_index(lon: float) -> int:
    lon %= 360.0
    n = min(int(lon * 27 / 360.0), 26)
    t = float(NAK) * n
    i0 = DASHA_ORDER.index(NAKSHATRA_LORDS[n])
    for k in range(9):
        width = float(NAK) * DASHA_YEARS[DASHA_ORDER[(i0 + k) % 9]] / 120
        if lon < t + width or k == 8:
            return n * 9 + k
        t += width
    return n * 9 + 8


def lords_of(lon: float) -> dict:
    """Sign lord, star (nakshatra) lord, sub lord and sub-sub lord of a longitude."""
    lon %= 360.0
    idx = _sub_index(lon)
    start, end, star, sub = sub_table()[idx]
    # sub-sub: divide this sub in the same proportions, starting from the sub lord
    span = float(end - start)
    t = float(start)
    i0 = DASHA_ORDER.index(sub)
    subsub = sub
    for k in range(9):
        ss = DASHA_ORDER[(i0 + k) % 9]
        w = span * DASHA_YEARS[ss] / 120
        if lon < t + w or k == 8:
            subsub = ss
            break
        t += w
    n = idx // 9
    return {"sign": SIGNS[int(lon // 30)], "sign_lord": SIGN_LORDS[int(lon // 30)], "nakshatra": NAKSHATRAS[n],
            "star_lord": star, "sub_lord": sub, "sub_sub_lord": subsub,
            "sub_start": float(start), "sub_end": float(end)}


# --- chart -----------------------------------------------------------------------------------

def placidus(jd: float, lat: float, lon: float) -> tuple[list[float], float, str]:
    """KP (Placidus, Krishnamurti ayanamsa) cusps 1..12, the MC, and the system used."""
    eph._setup(KP_AYANAMSA)
    system = "Placidus"
    try:
        cusps, ascmc = swe.houses_ex(jd, lat, lon, b"P", swe.FLG_SIDEREAL)
    except swe.Error:  # undefined near the poles
        cusps, ascmc = swe.houses_ex(jd, lat, lon, b"O", swe.FLG_SIDEREAL)
        system = "Porphyry (Placidus is undefined at this latitude)"
    if abs(lat) >= 66.0:
        system = "Placidus (unreliable above the polar circle)"
    return [c % 360.0 for c in cusps[:12]], ascmc[1] % 360.0, system


def house_of(lon: float, cusps: list[float]) -> int:
    for i in range(12):
        a, b = cusps[i], cusps[(i + 1) % 12]
        if (lon - a) % 360.0 < (b - a) % 360.0:
            return i + 1
    return 1


def _conjoined(a: float, b: float, orb: float = 10.0) -> bool:
    return abs((a - b + 180) % 360 - 180) <= orb


def build(jd: float, lat: float, lon: float, *, cusp_jd: float | None = None, ascendant: float | None = None) -> dict:
    """A KP chart. Planets at `jd`; cusps at `cusp_jd` (horary charts cast the
    cusps for the moment the chosen ascendant rises)."""
    cusps, mc, system = placidus(cusp_jd if cusp_jd is not None else jd, lat, lon)
    if ascendant is not None:  # guard against tiny root-finding residue
        cusps[0] = ascendant % 360.0
    pos = {p: eph.position(jd, p, KP_AYANAMSA) for p in PLANETS}
    lon_of = {p: pos[p][0] for p in PLANETS}
    retro = {p: (pos[p][2] < 0) for p in PLANETS if p not in (RAHU, KETU)}

    occupies = {p: house_of(lon_of[p], cusps) for p in PLANETS}
    owner_of_house = {h: SIGN_LORDS[int(cusps[h - 1] // 30)] for h in range(1, 13)}
    owns: dict[str, list[int]] = {p: [] for p in PLANETS}
    for h, o in owner_of_house.items():
        owns[o].append(h)

    planets = {}
    for p in PLANETS:
        l = lords_of(lon_of[p])
        planets[p] = {"longitude": round(lon_of[p], 4), "house": occupies[p], **l,
                      "retrograde": retro.get(p, True), "owns": owns[p]}

    # significations. Nodes own no houses; they act as agents of their sign lord
    # and of planets conjoined with them, and a planet in a node's star carries
    # the node's agency (KP Reader: "a planet in the star of Rahu gives Rahu's results").
    agent_rows: dict[str, list[tuple[int, object, str]]] = {}
    for node in (RAHU, KETU):
        sl = planets[node]["sign_lord"]
        rows = [(occupies[sl], "agent", sl)] + [(h, "agent", sl) for h in owns[sl]]
        for q in PLANETS:
            if q not in (node, RAHU, KETU) and _conjoined(lon_of[node], lon_of[q]):
                rows += [(occupies[q], "agent", q)] + [(h, "agent", q) for h in owns[q]]
        agent_rows[node] = rows

    def star_rows(star: str) -> list[tuple[int, object, str]]:
        if star in (RAHU, KETU):
            return [(occupies[star], 1, star)] + [(h, "star_agent", f"{star} for {via}") for h, _, via in agent_rows[star]]
        return [(occupies[star], 1, star)] + [(h, 3, star) for h in owns[star]]

    sig: dict[str, list[tuple[int, object, str]]] = {}
    for p in PLANETS:
        star = planets[p]["star_lord"]
        rows = star_rows(star)  # a planet in its own star signifies its own houses at the top levels
        rows += [(occupies[p], 2, p)] + [(h, 4, p) for h in owns[p]]
        if p in (RAHU, KETU):
            rows += agent_rows[p]
        sig[p] = rows
    houses_signified = {p: _strongest(rows) for p, rows in sig.items()}

    # house significators (A: in the star of occupants, B: occupants, C: in the star of the owner, D: owner)
    house_sig = {}
    for h in range(1, 13):
        occ = [p for p in PLANETS if occupies[p] == h]
        own = owner_of_house[h]
        a = [p for p in PLANETS if planets[p]["star_lord"] in occ]
        c = [p for p in PLANETS if planets[p]["star_lord"] == own]
        house_sig[h] = {"A": a, "B": occ, "C": c, "D": [own]}

    cusp_rows = []
    for h in range(1, 13):
        cusp_rows.append({"house": h, "longitude": round(cusps[h - 1], 4), **lords_of(cusps[h - 1])})

    return {"system": system, "ayanamsa": "Krishnamurti", "ayanamsa_value": round(eph.ayanamsa_value(jd, KP_AYANAMSA), 4),
            "cusps": cusp_rows, "planets": planets, "significations": houses_signified,
            "signification_detail": {p: [(h, lvl, via) for h, lvl, via in rows] for p, rows in sig.items()},
            "house_significators": house_sig, "mc": round(mc, 4)}


def _strongest(rows: list[tuple[int, object, str]]) -> dict[int, int]:
    """house -> strongest weight with which it is signified."""
    out: dict[int, int] = {}
    for h, lvl, _via in rows:
        out[h] = max(out.get(h, 0), LEVEL_WEIGHT[lvl])
    return dict(sorted(out.items()))


# --- judging a cusp -------------------------------------------------------------------------

def _grade(houses: dict[int, int], yes: set[int], deny: set[int]) -> tuple[float, list[int], list[int]]:
    y = sorted(h for h in houses if h in yes)
    d = sorted(h for h in houses if h in deny)
    ys = sum(houses[h] for h in y)
    ds = sum(houses[h] for h in d)
    if not y and not d:
        return 0.0, y, d
    if y and not d:
        return 2.0, y, d
    if d and not y:
        return -2.0, y, d
    raw = (ys - ds) / max(ys + ds, 1)
    return round(2.0 * raw, 2), y, d


def judge_cusp(chart: dict, house: int, yes: set[int], deny: set[int]) -> dict:
    """Four-step reading of a cuspal sub lord against the favourable and denial houses."""
    c = chart["cusps"][house - 1]
    csl = c["sub_lord"]
    p = chart["planets"]
    sigs = chart["significations"]
    star = p[csl]["star_lord"]
    sub_of_csl = p[csl]["sub_lord"]
    star_of_sub = p[sub_of_csl]["star_lord"]
    steps = [
        ("CSL itself", csl, sigs[csl]),
        ("CSL's star lord (what it brings)", star, sigs[star]),
        ("CSL's sub lord (confirms or spoils)", sub_of_csl, sigs[sub_of_csl]),
        ("sub lord's star lord", star_of_sub, sigs[star_of_sub]),
    ]
    weights = [0.3, 0.35, 0.25, 0.1]
    total = 0.0
    rows = []
    for (label, planet, houses), w in zip(steps, weights):
        g, y, d = _grade(houses, yes, deny)
        total += w * g
        rows.append({"step": label, "planet": planet, "houses": list(houses), "yes": y, "deny": d, "grade": g})
    notes = []
    if star not in (RAHU, KETU) and p[star]["retrograde"]:
        total -= 1.0
        notes.append(f"the CSL {csl} sits in the star of retrograde {star}: KP reads this as denial or a long delay "
                     f"while {star} stays retrograde")
    if csl not in (RAHU, KETU) and p[csl]["retrograde"]:
        total -= 0.5
        notes.append(f"the CSL {csl} is itself retrograde: delays and second attempts")
    return {"house": house, "cusp": c, "csl": csl, "steps": rows, "score": round(max(-2.0, min(2.0, total)), 2),
            "notes": notes}


def sensitivity(jd: float, lat: float, lon: float, house: int, max_minutes: int = 10) -> dict:
    """How many minutes of birth-time error change the sub lord of a cusp."""
    base = lords_of(placidus(jd, lat, lon)[0][house - 1])["sub_lord"]
    for m in range(1, max_minutes + 1):
        for sgn in (-1, 1):
            cusps = placidus(jd + sgn * m / 1440.0, lat, lon)[0]
            sl = lords_of(cusps[house - 1])["sub_lord"]
            if sl != base:
                return {"house": house, "sub_lord": base, "changes_at_minutes": sgn * m, "to": sl}
    return {"house": house, "sub_lord": base, "changes_at_minutes": None, "to": None}


# --- ruling planets ----------------------------------------------------------------------------

def _sunrise(jd: float, lat: float, lon: float) -> float | None:
    try:
        jd0 = jd - 1.0
        res, tret = swe.rise_trans(jd0, swe.SUN, swe.CALC_RISE | swe.BIT_DISC_CENTER, (lon, lat, 0.0))
        rise = tret[0]
        # walk forward to the last sunrise at or before jd
        nxt = rise
        while True:
            res, tret = swe.rise_trans(nxt + 0.01, swe.SUN, swe.CALC_RISE | swe.BIT_DISC_CENTER, (lon, lat, 0.0))
            if res != 0 or tret[0] > jd:
                return nxt
            nxt = tret[0]
    except Exception:  # noqa: BLE001 - polar day/night: fall back to civil day
        return None


def day_lord(jd: float, lat: float, lon: float, tz) -> str:
    """Vedic weekday lord: the day runs from sunrise to sunrise."""
    rise = _sunrise(jd, lat, lon)
    ref = rise if rise is not None else jd
    local = eph.datetime_from_jd(ref).astimezone(tz)
    return WEEKDAY_LORDS[local.weekday()]


def ruling_planets(jd: float, lat: float, lon: float, tz) -> dict:
    cusps, _, _ = placidus(jd, lat, lon)
    moon = eph.position(jd, MOON, KP_AYANAMSA)[0]
    asc = cusps[0]
    ml, al = lords_of(moon), lords_of(asc)
    dl = day_lord(jd, lat, lon, tz)
    order = [("Day lord", dl), ("Moon sign lord", ml["sign_lord"]), ("Moon star lord", ml["star_lord"]),
             ("Moon sub lord", ml["sub_lord"]), ("Lagna sign lord", al["sign_lord"]),
             ("Lagna star lord", al["star_lord"]), ("Lagna sub lord", al["sub_lord"])]
    rps = []
    for _, p in order:
        if p not in rps:
            rps.append(p)
    nodes = []
    for node in (RAHU, KETU):
        nlon = eph.position(jd, node, KP_AYANAMSA)[0]
        nsign_lord = SIGN_LORDS[int(nlon // 30)]
        conj = [p for p in rps if p not in (RAHU, KETU) and int(eph.position(jd, p, KP_AYANAMSA)[0] // 30) == int(nlon // 30)]
        if nsign_lord in rps or conj:
            nodes.append({"node": node, "represents": sorted(set(([nsign_lord] if nsign_lord in rps else []) + conj))})
            if node not in rps:
                rps.append(node)
    return {"moment_utc": eph.datetime_from_jd(jd).isoformat(), "list": order, "planets": rps, "nodes": nodes,
            "moon": ml, "lagna": al}


# --- horary ----------------------------------------------------------------------------------

def _asc_at(jd: float, lat: float, lon: float) -> float:
    return placidus(jd, lat, lon)[0][0]


def moment_for_ascendant(target: float, jd: float, lat: float, lon: float) -> float:
    """The moment nearest `jd` at which `target` (sidereal KP) is rising."""
    def f(t: float) -> float:
        return (_asc_at(t, lat, lon) - target + 180.0) % 360.0 - 180.0

    best = None
    step = 10 / 1440.0
    t0 = jd - 0.55
    prev_t, prev_v = t0, f(t0)
    t = t0 + step
    while t <= jd + 0.55:
        v = f(t)
        if prev_v < 0 <= v and v - prev_v < 90:
            a, b, fa = prev_t, t, prev_v
            for _ in range(40):
                m = (a + b) / 2
                fm = f(m)
                if (fa < 0) == (fm < 0):
                    a, fa = m, fm
                else:
                    b = m
            root = (a + b) / 2
            if best is None or abs(root - jd) < abs(best - jd):
                best = root
        prev_t, prev_v = t, v
        t += step
    return best if best is not None else jd


def horary_chart(number: int, jd: float, lat: float, lon: float) -> dict:
    """KP horary (Prashna) chart for a number 1-249 judged at `jd` and place."""
    if not 1 <= number <= 249:
        raise ValueError("KP horary numbers run from 1 to 249")
    seg = horary_table()[number - 1]
    asc = seg["start"]
    cusp_jd = moment_for_ascendant(asc, jd, lat, lon)
    chart = build(jd, lat, lon, cusp_jd=cusp_jd, ascendant=asc)
    chart["horary"] = {"number": number, "segment": seg, "cusp_moment_utc": eph.datetime_from_jd(cusp_jd).isoformat()}
    return chart


def describe_significations(chart: dict, planet: str) -> str:
    rows = chart["signification_detail"][planet]
    parts = []
    seen = set()
    for h, lvl, via in rows:
        key = (h, lvl, via)
        if key in seen:
            continue
        seen.add(key)
        if lvl == "agent":
            parts.append(f"{h} (agent of {via})")
        elif lvl == "star_agent":
            parts.append(f"{h} (via star lord {via})")
        elif lvl in (1, 3):
            parts.append(f"{h} ({LEVEL_TEXT[lvl]} via {via})")
        else:
            parts.append(f"{h} ({LEVEL_TEXT[lvl]})")
    return ", ".join(parts)


def now_jd() -> float:
    return eph.jd_from_datetime(datetime.now(timezone.utc))


__all__ = ["build", "horary_chart", "horary_table", "judge_cusp", "lords_of", "ruling_planets", "sensitivity",
           "sub_table", "describe_significations", "now_jd", "timedelta"]
