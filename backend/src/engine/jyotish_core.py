"""Natal chart engine: D1/D9/D10, Nakshatras, dignities, functional nature,
Vimshottari dashas and Ashtakavarga.

The public entry point is :func:`build_natal_chart`, which returns a plain,
JSON-serialisable dict (the "Natal Blueprint") that is stored in DynamoDB and
re-used by the transit scanner.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from . import ephemeris as eph
from .constants import (
    ASHTAKAVARGA_RULES, COMBUSTION_ORB, COMBUSTION_ORB_RETRO, DASHA_ORDER, DASHA_YEARS,
    DEBILITATION, EXALTATION, KAKSHYA_LORDS, KAKSHYA_SPAN, KETU, LAGNA, MOOLATRIKONA, MOON, NAKSHATRA_LORDS, NAKSHATRAS, NATURAL_BENEFICS,
    NATURAL_ENEMIES, NATURAL_FRIENDS, OWN_SIGNS, PLANETS, PUSHKARA_BHAGA, RAHU,
    SEVEN_PLANETS, SIGN_ELEMENT, SIGN_LORDS, SIGN_MODALITY, SIGNS, SUN,
)

ENGINE_VERSION = "1.0.0"
# Length of a Vimshottari year in days. 365.25 (Julian year) is the most common
# software convention (e.g. Jagannatha Hora default); configurable for purists.
DASHA_YEAR_DAYS = 365.25


# --- basic helpers ---------------------------------------------------------------

def norm(x: float) -> float:
    return x % 360.0


def sign_of(lon: float) -> int:
    return int(norm(lon) // 30)


def deg_in_sign(lon: float) -> float:
    return norm(lon) % 30.0


def dms(deg: float) -> str:
    d = int(deg)
    m_float = (deg - d) * 60
    m = int(m_float)
    s = int(round((m_float - m) * 60))
    if s == 60:
        s, m = 0, m + 1
    if m == 60:
        m, d = 0, d + 1
    return f"{d}°{m:02d}'{s:02d}\""


def fmt_lon(lon: float) -> str:
    return f"{dms(deg_in_sign(lon))} {SIGNS[sign_of(lon)]}"


def house_from(sign: int, ref_sign: int) -> int:
    """1-based house of `sign` counted from `ref_sign`."""
    return (sign - ref_sign) % 12 + 1


def angular_distance(a: float, b: float) -> float:
    """Smallest absolute separation in degrees (0..180)."""
    d = abs(norm(a) - norm(b)) % 360.0
    return 360.0 - d if d > 180 else d


def signed_diff(a: float, b: float) -> float:
    """a - b normalised to (-180, 180]."""
    d = (a - b) % 360.0
    return d - 360.0 if d > 180 else d


# --- nakshatra -------------------------------------------------------------------------

def nakshatra_info(lon: float) -> dict:
    lon = norm(lon)
    # Multiply before dividing so exact boundaries (e.g. 40° = start of Rohini)
    # are not lost to floating-point error in 360/27.
    scaled = lon * 27.0 / 360.0
    idx = min(int(scaled), 26)
    pada = min(int(lon * 108.0 / 360.0) - idx * 4, 3) + 1
    return {
        "index": idx,
        "name": NAKSHATRAS[idx],
        "pada": pada,
        "lord": NAKSHATRA_LORDS[idx],
        "fraction_elapsed": scaled - idx,
    }


# --- divisional charts -----------------------------------------------------------------

def navamsa_sign(lon: float) -> int:
    """D9 sign. Each 3°20' navamsa runs continuously through the zodiac from Aries,
    which reproduces the classical rule (movable: same sign, fixed: 9th, dual: 5th)."""
    return int(norm(lon) * 9 // 30) % 12


def dasamsa_sign(lon: float) -> int:
    """D10 sign: odd signs start from the sign itself, even signs from the 9th."""
    s = sign_of(lon)
    part = int(deg_in_sign(lon) // 3)
    start = s if s % 2 == 0 else (s + 8) % 12  # index 0 (Aries) is an odd sign
    return (start + part) % 12


PUSHKARA_NAVAMSA_SLOTS = {
    # element -> 0-based navamsa index within the sign
    "fire": [6, 8], "earth": [2, 4], "air": [5, 7], "water": [0, 2],
}


def is_pushkara_navamsa(lon: float) -> bool:
    s = sign_of(lon)
    idx = int(deg_in_sign(lon) // (30 / 9))
    return idx in PUSHKARA_NAVAMSA_SLOTS[SIGN_ELEMENT[s]]


def is_pushkara_bhaga(lon: float, orb: float = 1.0) -> bool:
    return abs(deg_in_sign(lon) - PUSHKARA_BHAGA[sign_of(lon)]) <= orb


# --- dignity ---------------------------------------------------------------------------

def dignity(planet: str, lon: float) -> str:
    s = sign_of(lon)
    d = deg_in_sign(lon)
    if planet in EXALTATION and EXALTATION[planet][0] == s:
        return "exalted"
    if planet in DEBILITATION and DEBILITATION[planet][0] == s:
        return "debilitated"
    if planet in MOOLATRIKONA:
        ms, lo, hi = MOOLATRIKONA[planet]
        if s == ms and lo <= d < hi:
            return "moolatrikona"
    if s in OWN_SIGNS.get(planet, []):
        return "own"
    lord = SIGN_LORDS[s]
    if planet in NATURAL_FRIENDS:
        if lord in NATURAL_FRIENDS[planet]:
            return "friend"
        if lord in NATURAL_ENEMIES[planet]:
            return "enemy"
        return "neutral"
    return "neutral"


def sign_dignity(planet: str, sign: int) -> str:
    """Dignity by sign only (used for divisional charts)."""
    if planet in EXALTATION and EXALTATION[planet][0] == sign:
        return "exalted"
    if planet in DEBILITATION and DEBILITATION[planet][0] == sign:
        return "debilitated"
    if sign in OWN_SIGNS.get(planet, []):
        return "own"
    lord = SIGN_LORDS[sign]
    if planet in NATURAL_FRIENDS:
        if lord in NATURAL_FRIENDS[planet]:
            return "friend"
        if lord in NATURAL_ENEMIES[planet]:
            return "enemy"
    return "neutral"


def combustion_orb(planet: str, retrograde: bool) -> float | None:
    if retrograde and planet in COMBUSTION_ORB_RETRO:
        return COMBUSTION_ORB_RETRO[planet]
    return COMBUSTION_ORB.get(planet)


def is_combust(planet: str, lon: float, sun_lon: float, retrograde: bool) -> bool:
    orb = combustion_orb(planet, retrograde)
    return orb is not None and angular_distance(lon, sun_lon) <= orb


# --- functional nature (Parashari, per Lagna) -------------------------------------------

def lordships(lagna_sign: int) -> dict[str, list[int]]:
    owned: dict[str, list[int]] = {p: [] for p in SEVEN_PLANETS}
    for h in range(1, 13):
        owned[SIGN_LORDS[(lagna_sign + h - 1) % 12]].append(h)
    return owned


def badhaka_house(lagna_sign: int) -> int:
    return {"movable": 11, "fixed": 9, "dual": 7}[SIGN_MODALITY[lagna_sign]]


def functional_nature(lagna_sign: int) -> dict[str, dict]:
    """Classify the seven planets for this Lagna (Laghu Parashari principles).

    Rules applied, in order:
      * Owns a kendra (4/7/10) AND a trikona (5/9) -> Yogakaraka.
      * Lagna lord -> Functional Benefic (even if it also owns the 6th/8th).
      * Owns a trikona (5/9): benefic, or Mixed if the other house is 3/6/8/11.
      * Owns 3/6/11, or the 8th (except Sun/Moon) -> Functional Malefic.
      * Natural benefic owning only kendras -> Neutral (Kendradhipati dosha).
      * Natural malefic owning a kendra -> Neutral (loses maleficence).
      * Owns only 2/12 -> Neutral (results follow association).
    Maraka (lords of 2 & 7) and Badhaka tags are reported separately.
    """
    owned = lordships(lagna_sign)
    badhaka = badhaka_house(lagna_sign)
    out: dict[str, dict] = {}
    for p, houses in owned.items():
        hs = set(houses)
        kendra = hs & {4, 7, 10}
        trikona = hs & {5, 9}
        dusthana_like = hs & {3, 6, 8, 11}
        if p in (SUN, MOON):
            dusthana_like -= {8}
        if kendra and trikona:
            nature = "Yogakaraka"
        elif 1 in hs:
            nature = "Functional Benefic"
        elif trikona:
            nature = "Mixed" if dusthana_like else "Functional Benefic"
        elif dusthana_like:
            nature = "Functional Malefic"
        elif kendra:
            nature = "Neutral"
        else:
            nature = "Neutral"
        tags = []
        if hs & {2, 7}:
            tags.append("Maraka")
        if badhaka in hs:
            tags.append("Badhaka")
        if kendra and p in NATURAL_BENEFICS and not trikona and 1 not in hs:
            tags.append("Kendradhipati dosha")
        out[p] = {"nature": nature, "houses_owned": sorted(houses), "tags": tags}
    return out


# --- neechabhanga ------------------------------------------------------------------------

def neechabhanga(planet: str, planets: dict, lagna_sign: int) -> list[str]:
    """Return the reasons (if any) the debilitation of `planet` is cancelled."""
    if planet not in DEBILITATION or planets[planet]["dignity"] != "debilitated":
        return []
    deb_sign = planets[planet]["sign_index"]
    moon_sign = planets[MOON]["sign_index"]
    reasons = []
    deb_lord = SIGN_LORDS[deb_sign]
    # Planet exalted in the debilitation sign.
    exalt_lord = next((p for p, (s, _) in EXALTATION.items() if s == deb_sign and p in SEVEN_PLANETS), None)

    def in_kendra(p: str, ref: int) -> bool:
        return house_from(planets[p]["sign_index"], ref) in (1, 4, 7, 10)

    if deb_lord in planets and (in_kendra(deb_lord, lagna_sign) or in_kendra(deb_lord, moon_sign)):
        reasons.append(f"{deb_lord} (lord of debilitation sign) is in a kendra from Lagna/Moon")
    if exalt_lord and exalt_lord != deb_lord and (in_kendra(exalt_lord, lagna_sign) or in_kendra(exalt_lord, moon_sign)):
        reasons.append(f"{exalt_lord} (exalts in {SIGNS[deb_sign]}) is in a kendra from Lagna/Moon")
    if exalt_lord and deb_lord in planets and exalt_lord != deb_lord:  # e.g. Venus in Virgo: both are Mercury
        if house_from(planets[deb_lord]["sign_index"], planets[exalt_lord]["sign_index"]) in (1, 4, 7, 10):
            reasons.append(f"{deb_lord} and {exalt_lord} are in mutual kendras")
    if planets[planet]["d9_dignity"] == "exalted":
        reasons.append("exalted in Navamsa")
    if deb_lord in planets:
        lord_sign = planets[deb_lord]["sign_index"]
        if lord_sign == deb_sign:
            reasons.append(f"conjunct its dispositor {deb_lord}")
        elif lord_sign == (deb_sign + 6) % 12:
            reasons.append(f"aspected by its dispositor {deb_lord} (7th aspect)")
    return reasons


# --- Vimshottari -----------------------------------------------------------------------

def _years_to_td(years: float) -> timedelta:
    return timedelta(days=years * DASHA_YEAR_DAYS)


def vimshottari(moon_lon: float, birth_utc: datetime, years_span: int = 100, levels: int = 3) -> dict:
    """Vimshottari tree from birth. Returns balance info and nested periods
    (MD -> AD -> PD) with ISO-8601 UTC start/end."""
    nak = nakshatra_info(moon_lon)
    first_lord = nak["lord"]
    remaining_fraction = 1.0 - nak["fraction_elapsed"]
    balance_years = DASHA_YEARS[first_lord] * remaining_fraction
    # The first MD conceptually started before birth.
    md_start = birth_utc - _years_to_td(DASHA_YEARS[first_lord] * nak["fraction_elapsed"])
    end_limit = birth_utc + _years_to_td(years_span)

    def sub_periods(lord: str, start: datetime, total_years: float, depth: int) -> list[dict]:
        out = []
        idx = DASHA_ORDER.index(lord)
        t = start
        for i in range(9):
            sub = DASHA_ORDER[(idx + i) % 9]
            yrs = total_years * DASHA_YEARS[sub] / 120.0
            end = t + _years_to_td(yrs)
            node = {"lord": sub, "start": t.isoformat(), "end": end.isoformat()}
            if depth > 1:
                node["sub"] = sub_periods(sub, t, yrs, depth - 1)
            out.append(node)
            t = end
        return out

    mahadashas = []
    idx = DASHA_ORDER.index(first_lord)
    t = md_start
    i = 0
    while t < end_limit:
        lord = DASHA_ORDER[(idx + i) % 9]
        yrs = DASHA_YEARS[lord]
        end = t + _years_to_td(yrs)
        node = {"lord": lord, "start": t.isoformat(), "end": end.isoformat()}
        if levels > 1:
            node["sub"] = sub_periods(lord, t, yrs, levels - 1)
        mahadashas.append(node)
        t = end
        i += 1
    return {
        "system": "Vimshottari",
        "year_days": DASHA_YEAR_DAYS,
        "birth_nakshatra": nak["name"],
        "birth_dasha_lord": first_lord,
        "balance_at_birth_years": round(balance_years, 6),
        "mahadashas": mahadashas,
    }


def active_dasha(dasha_tree: dict, when: datetime) -> dict:
    """Return the active MD/AD/PD (with start/end) at `when`."""
    iso = when.astimezone(timezone.utc)
    out = {}
    level_names = ["mahadasha", "antardasha", "pratyantardasha"]
    nodes = dasha_tree["mahadashas"]
    for name in level_names:
        found = None
        for n in nodes:
            if datetime.fromisoformat(n["start"]) <= iso < datetime.fromisoformat(n["end"]):
                found = n
                break
        if not found:
            break
        out[name] = {"lord": found["lord"], "start": found["start"], "end": found["end"]}
        nodes = found.get("sub", [])
    return out


def dasha_changes_between(dasha_tree: dict, start: datetime, end: datetime) -> list[dict]:
    """All MD/AD/PD starts within [start, end)."""
    out = []

    def walk(nodes, level, parents):
        for n in nodes:
            s = datetime.fromisoformat(n["start"])
            e = datetime.fromisoformat(n["end"])
            if e < start or s > end:
                continue
            if start <= s < end:
                out.append({"level": level, "lord": n["lord"], "start": n["start"], "end": n["end"], "parents": parents})
            if "sub" in n:
                walk(n["sub"], level + 1, parents + [n["lord"]])

    walk(dasha_tree["mahadashas"], 1, [])
    return out


# --- Ashtakavarga ---------------------------------------------------------------------

def ashtakavarga(sign_positions: dict[str, int]) -> dict:
    """Compute BAV for the 7 planets, SAV, and the prastara (which contributor
    gave a bindu in which sign) needed for Kakshya analysis.

    `sign_positions` must contain the 7 planets plus 'Lagna' (0-based signs).
    """
    bav: dict[str, list[int]] = {}
    prastara: dict[str, list[list[str]]] = {}
    for planet, rules in ASHTAKAVARGA_RULES.items():
        bindus = [0] * 12
        donors: list[list[str]] = [[] for _ in range(12)]
        for contributor, houses in rules.items():
            ref = sign_positions[contributor]
            for h in houses:
                s = (ref + h - 1) % 12
                bindus[s] += 1
                donors[s].append(contributor)
        bav[planet] = bindus
        prastara[planet] = donors
    sav = [sum(bav[p][s] for p in bav) for s in range(12)]
    return {"bav": bav, "sav": sav, "prastara": prastara, "sav_total": sum(sav)}


def kakshya(lon: float) -> dict:
    idx = int(deg_in_sign(lon) // KAKSHYA_SPAN)
    return {"index": idx, "lord": KAKSHYA_LORDS[idx], "start_deg": idx * KAKSHYA_SPAN, "end_deg": (idx + 1) * KAKSHYA_SPAN}


def kakshya_has_bindu(planet: str, lon: float, prastara: dict) -> bool | None:
    """Does the transiting `planet` hold a bindu in the Kakshya it occupies?"""
    if planet not in prastara:
        return None
    k = kakshya(lon)
    return k["lord"] in prastara[planet][sign_of(lon)]


# --- full chart ---------------------------------------------------------------------

def resolve_birth_datetime(date_str: str, time_str: str, tz_name: str) -> tuple[datetime, list[str]]:
    """Local civil birth time -> aware datetime, with DST ambiguity warnings."""
    warnings = []
    parts = [int(x) for x in time_str.split(":")]
    while len(parts) < 3:
        parts.append(0)
    y, m, d = (int(x) for x in date_str.split("-"))
    tz = ZoneInfo(tz_name)
    naive = datetime(y, m, d, parts[0], parts[1], parts[2])
    a0 = naive.replace(tzinfo=tz, fold=0)
    a1 = naive.replace(tzinfo=tz, fold=1)
    if a0.utcoffset() != a1.utcoffset():
        warnings.append(
            "Birth time falls in a daylight-saving transition; the first occurrence was used."
        )
    # Non-existent local time (spring forward) round-trip check.
    rt = a0.astimezone(timezone.utc).astimezone(tz)
    if rt.replace(tzinfo=None) != naive:
        warnings.append("Birth time does not exist in local civil time (DST gap); interpreted with the pre-transition offset.")
    return a0, warnings


def build_natal_chart(
    date_str: str, time_str: str, lat: float, lon: float, tz_name: str,
    ayanamsa: str = eph.DEFAULT_AYANAMSA, name: str | None = None, place: str | None = None,
) -> dict:
    birth_local, warnings = resolve_birth_datetime(date_str, time_str, tz_name)
    birth_utc = birth_local.astimezone(timezone.utc)
    jd = eph.jd_from_datetime(birth_utc)

    asc, mc, cusps = eph.ascendant_and_cusps(jd, lat, lon, ayanamsa)
    lagna_sign = sign_of(asc)

    raw = {p: eph.position(jd, p, ayanamsa) for p in PLANETS}
    sun_lon = raw[SUN][0]

    planets: dict[str, dict] = {}
    for p in PLANETS:
        plon, plat, spd = raw[p]
        retro = spd < 0 if p not in (RAHU, KETU) else True
        s = sign_of(plon)
        d9 = navamsa_sign(plon)
        d10 = dasamsa_sign(plon)
        planets[p] = {
            "longitude": round(plon, 6),
            "formatted": fmt_lon(plon),
            "sign": SIGNS[s],
            "sign_index": s,
            "degree_in_sign": round(deg_in_sign(plon), 6),
            "speed": round(spd, 6),
            "retrograde": retro,
            "nakshatra": nakshatra_info(plon),
            "house": house_from(s, lagna_sign),
            "chalit_house": chalit_house(plon, cusps),
            "dignity": dignity(p, plon),
            "d9_sign": SIGNS[d9],
            "d9_sign_index": d9,
            "d9_house": house_from(d9, navamsa_sign(asc)),
            "d9_dignity": sign_dignity(p, d9),
            "vargottama": d9 == s,
            "pushkara_navamsa": is_pushkara_navamsa(plon),
            "pushkara_bhaga": is_pushkara_bhaga(plon),
            "d10_sign": SIGNS[d10],
            "d10_sign_index": d10,
            "d10_house": house_from(d10, dasamsa_sign(asc)),
            "combust": (p not in (SUN, RAHU, KETU)) and is_combust(p, plon, sun_lon, retro),
            "kakshya": kakshya(plon),
        }
    for p in SEVEN_PLANETS:
        planets[p]["neechabhanga"] = neechabhanga(p, planets, lagna_sign)

    lagna = {
        "longitude": round(asc, 6),
        "formatted": fmt_lon(asc),
        "sign": SIGNS[lagna_sign],
        "sign_index": lagna_sign,
        "degree_in_sign": round(deg_in_sign(asc), 6),
        "nakshatra": nakshatra_info(asc),
        "lord": SIGN_LORDS[lagna_sign],
        "d9_sign": SIGNS[navamsa_sign(asc)],
        "d9_sign_index": navamsa_sign(asc),
        "d10_sign": SIGNS[dasamsa_sign(asc)],
        "d10_sign_index": dasamsa_sign(asc),
        "midheaven": round(mc, 6),
    }

    sign_positions = {p: planets[p]["sign_index"] for p in SEVEN_PLANETS}
    sign_positions[LAGNA] = lagna_sign
    av = ashtakavarga(sign_positions)

    houses = []
    for h in range(1, 13):
        s = (lagna_sign + h - 1) % 12
        houses.append({
            "house": h, "sign": SIGNS[s], "sign_index": s, "lord": SIGN_LORDS[s],
            "occupants": [p for p in PLANETS if planets[p]["sign_index"] == s],
            "sav": av["sav"][s],
            "chalit_cusp": round(cusps[h - 1], 6),
        })

    dashas = vimshottari(planets[MOON]["longitude"], birth_utc)

    return {
        "engine_version": ENGINE_VERSION,
        "ephemeris": eph.ephemeris_source(),
        "ayanamsa": ayanamsa,
        "ayanamsa_value": round(eph.ayanamsa_value(jd, ayanamsa), 6),
        "node_type": eph.NODE_TYPE,
        "name": name,
        "birth": {
            "date": date_str, "time": time_str, "timezone": tz_name, "place": place,
            "latitude": lat, "longitude": lon,
            "local_iso": birth_local.isoformat(), "utc_iso": birth_utc.isoformat(),
            "julian_day_ut": jd,
        },
        "warnings": warnings,
        "lagna": lagna,
        "planets": planets,
        "houses": houses,
        "moon_sign": planets[MOON]["sign"],
        "moon_sign_index": planets[MOON]["sign_index"],
        "functional_nature": functional_nature(lagna_sign),
        "ashtakavarga": av,
        "dashas": dashas,
    }


def chalit_house(lon: float, cusps: list[float]) -> int:
    """Sripati bhava: cusps[] are bhava madhya (mid-points of houses); the
    boundaries (sandhi) lie half-way between consecutive madhyas."""
    for i in range(12):
        a = cusps[i]
        b = cusps[(i + 1) % 12]
        prev = cusps[(i - 1) % 12]
        start = norm(prev + norm(a - prev) / 2)
        end = norm(a + norm(b - a) / 2)
        span = norm(end - start)
        if norm(lon - start) < span:
            return i + 1
    return 1


def compact_natal(natal: dict) -> dict:
    """Smaller view of the chart used in LLM prompts and emails (no full dasha tree)."""
    now = datetime.now(timezone.utc)
    return {
        "lagna": {k: natal["lagna"][k] for k in ("formatted", "sign", "nakshatra", "lord")},
        "planets": {
            p: {k: v[k] for k in ("formatted", "house", "retrograde", "dignity", "d9_sign", "d9_dignity",
                                   "vargottama", "d10_sign", "d10_house", "combust") }
            | {"nakshatra": f"{v['nakshatra']['name']} pada {v['nakshatra']['pada']}"}
            for p, v in natal["planets"].items()
        },
        "functional_nature": natal["functional_nature"],
        "sav": natal["ashtakavarga"]["sav"],
        "active_dasha": active_dasha(natal["dashas"], now),
    }
