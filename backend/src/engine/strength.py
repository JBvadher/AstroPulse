"""Planet and house strength for question analysis (Parashari).

Everything here is a classical, rule-based measure so that each judgement can
be traced to a chart factor:

* Panchadha maitri (compound relationship) = natural + temporal friendship
  (BPHS ch. 3): temporal friends sit in the 2nd, 3rd, 4th, 10th, 11th or 12th
  from a planet.
* Vimshopaka bala on the Shodashavarga scheme (BPHS ch. 7): own sign or
  exaltation 20, great friend 18, friend 15, neutral 10, enemy 7, great enemy 5,
  weighted by varga (D1 3.5, D9 3, D60 4 ...), out of 20.
* Graha drishti by sign (full aspects only): every planet the 7th, Mars 4/8,
  Jupiter 5/9, Saturn 3/10; Rahu/Ketu 5/7/9 (widely used convention).
* Graha yuddha: two of Mars, Mercury, Jupiter, Venus, Saturn within 1°.
"""
from __future__ import annotations

from .constants import (
    DEBILITATION, EXALTATION, GRAHA_DRISHTI, JUPITER, KETU, MARS, MERCURY, MOON, MOOLATRIKONA,
    NATURAL_BENEFICS, NATURAL_ENEMIES, NATURAL_FRIENDS, OWN_SIGNS, PLANETS, RAHU, SATURN,
    SEVEN_PLANETS, SIGN_LORDS, SIGNS, SUN, VENUS,
)
from . import calibration
from .vargas import SHODASHAVARGA, VIMSHOPAKA_WEIGHTS, varga_sign

RELATION_NAMES = ["great enemy", "enemy", "neutral", "friend", "great friend"]
VIMSHOPAKA_POINTS = {"great enemy": 5, "enemy": 7, "neutral": 10, "friend": 15, "great friend": 18}
KENDRA, TRIKONA, DUSTHANA, UPACHAYA = {1, 4, 7, 10}, {1, 5, 9}, {6, 8, 12}, {3, 6, 10, 11}
TRUE_PLANETS = [MARS, MERCURY, JUPITER, VENUS, SATURN]


def ordinal(n: int) -> str:
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def house_of(sign: int, ref: int) -> int:
    return (sign - ref) % 12 + 1


def natural_relation(a: str, b: str) -> int:
    """+1 friend, 0 neutral, -1 enemy (nodes treated as neutral to all)."""
    if a not in NATURAL_FRIENDS or b not in NATURAL_FRIENDS:
        return 0
    if b in NATURAL_FRIENDS[a]:
        return 1
    if b in NATURAL_ENEMIES[a]:
        return -1
    return 0


def temporal_relation(sign_a: int, sign_b: int) -> int:
    return 1 if house_of(sign_b, sign_a) in (2, 3, 4, 10, 11, 12) else -1


def compound_relations(signs: dict[str, int]) -> dict[str, dict[str, str]]:
    """Panchadha maitri among the seven planets: rel[a][b] = how a regards b."""
    rel: dict[str, dict[str, str]] = {}
    for a in SEVEN_PLANETS:
        rel[a] = {}
        for b in SEVEN_PLANETS:
            if a == b:
                continue
            total = natural_relation(a, b) + temporal_relation(signs[a], signs[b])
            rel[a][b] = RELATION_NAMES[total + 2]
    return rel


def sign_dignity(planet: str, sign: int, deg: float | None = None, rel: dict | None = None) -> str:
    """exalted / moolatrikona / own / great friend ... great enemy / debilitated."""
    if planet in EXALTATION and EXALTATION[planet][0] == sign:
        return "exalted"
    if planet in DEBILITATION and DEBILITATION[planet][0] == sign:
        return "debilitated"
    if deg is not None and planet in MOOLATRIKONA:
        ms, lo, hi = MOOLATRIKONA[planet]
        if sign == ms and lo <= deg < hi:
            return "moolatrikona"
    if sign in OWN_SIGNS.get(planet, []):
        return "own"
    lord = SIGN_LORDS[sign]
    if planet in (RAHU, KETU):
        return "neutral"
    if rel and planet in rel and lord in rel[planet]:
        return rel[planet][lord]
    return {1: "friend", 0: "neutral", -1: "enemy"}[natural_relation(planet, lord)]


DIGNITY_SCORE = {"exalted": 2.0, "moolatrikona": 1.5, "own": 1.5, "great friend": 1.0, "friend": 0.5,
                 "neutral": 0.0, "enemy": -0.5, "great enemy": -1.0, "debilitated": -2.0}


def vimshopaka(planet: str, lon: float, rel: dict) -> dict:
    """Shodashavarga Vimshopaka bala (out of 20) plus the vargas where the planet
    is in its own sign or exalted (classical 'amsa' count)."""
    total = 0.0
    good, bad = [], []
    for n in SHODASHAVARGA:
        s = varga_sign(lon, n)
        dig = sign_dignity(planet, s, rel=rel)
        if dig in ("exalted", "own", "moolatrikona"):
            pts = 20
            good.append(f"D{n}")
        else:
            pts = VIMSHOPAKA_POINTS.get(dig, 10)
            if dig == "debilitated":
                bad.append(f"D{n}")
                lord = SIGN_LORDS[s]
                pts = VIMSHOPAKA_POINTS.get(rel.get(planet, {}).get(lord, "neutral"), 10) if planet in rel else 7
        total += VIMSHOPAKA_WEIGHTS[n] * pts / 20.0
    return {"score": round(total, 2), "own_or_exalted_in": good, "debilitated_in": bad}


def aspects_on_sign(signs: dict[str, int], target_sign: int, exclude: str | None = None) -> list[str]:
    """Planets whose sign-based graha drishti falls on target_sign."""
    out = []
    for p in PLANETS:
        if p == exclude or p not in signs:
            continue
        for h in GRAHA_DRISHTI[p]:
            if (signs[p] + h - 1) % 12 == target_sign:
                out.append(p)
                break
    return out


def graha_yuddha(longitudes: dict[str, float], latitudes: dict[str, float] | None = None) -> list[dict]:
    """Planetary wars among the five true planets (within 1°). Winner: the one
    further north in latitude (Surya Siddhanta); without latitudes, the brighter
    natural benefic wins as a fallback."""
    wars = []
    for i, a in enumerate(TRUE_PLANETS):
        for b in TRUE_PLANETS[i + 1:]:
            d = abs((longitudes[a] - longitudes[b] + 180) % 360 - 180)
            if d <= 1.0:
                if latitudes and a in latitudes and b in latitudes:
                    winner = a if latitudes[a] > latitudes[b] else b
                else:
                    winner = a if a in (JUPITER, VENUS) else b
                wars.append({"planets": [a, b], "separation": round(d, 3), "winner": winner,
                             "loser": b if winner == a else a})
    return wars


def planet_condition(planet: str, natal: dict, rel: dict, wars: list[dict]) -> dict:
    """A compact, explainable strength profile for one natal planet.

    Base: Shodashavarga Vimshopaka (20 = dignified in every varga, 10 = neutral),
    mapped to -1..+2. Classical modifiers: kendra/trikona placement, dusthana
    placement, combustion, planetary war, cancelled debilitation and full
    aspects of Jupiter (protective) or Saturn/Mars/Rahu (afflicting)."""
    p = natal["planets"][planet]
    lagna_sign = natal["lagna"]["sign_index"]
    signs = {k: v["sign_index"] for k, v in natal["planets"].items()}
    dig = sign_dignity(planet, p["sign_index"], p["degree_in_sign"], rel)
    d9 = sign_dignity(planet, p["d9_sign_index"], rel=rel)
    house = p["house"]
    notes = [f"{dig} in {p['sign']} (D1)", f"{d9} in D9 {p['d9_sign']}"]
    vb = vimshopaka(planet, p["longitude"], rel) if planet in SEVEN_PLANETS else None
    if vb:
        score = (vb["score"] - 10.0) / 5.0
        notes.append(f"Vimshopaka {vb['score']}/20" + (f", dignified in {', '.join(vb['own_or_exalted_in'][:6])}"
                                                        if vb["own_or_exalted_in"] else ""))
    else:
        score = 0.5 * DIGNITY_SCORE.get(dig, 0) + 0.25 * DIGNITY_SCORE.get(d9, 0)
    if p.get("vargottama"):
        score += 0.3
        notes.append("vargottama (same sign in D1 and D9): steady and reliable")
    if p.get("neechabhanga"):
        score += 0.7
        notes.append("debilitation cancelled (neecha bhanga): " + "; ".join(p["neechabhanga"]))
    if house in KENDRA or house in (5, 9):
        score += 0.3
        notes.append(f"in the {ordinal(house)} house (kendra/trikona): able to act")
    elif house in DUSTHANA:
        score -= 0.4
        notes.append(f"in the {ordinal(house)} house (dusthana): its matters meet obstacles")
    if p.get("combust"):
        if planet == MERCURY:
            score -= 0.3
            notes.append("combust (Mercury is always near the Sun and suffers least from combustion)")
        else:
            score -= 0.7
            notes.append("combust (too close to the Sun): its significations are overshadowed")
    if p.get("retrograde") and planet not in (RAHU, KETU):
        score += 0.1
        notes.append("retrograde: strong (cheshta bala) but delivers in an irregular, delayed or repeated way")
    for w in wars:
        if planet in w["planets"]:
            if w["loser"] == planet:
                score -= 0.8
                notes.append(f"loses a planetary war with {w['winner']} ({w['separation']}° apart)")
            else:
                score += 0.2
                notes.append(f"wins a planetary war with {w['loser']}")
    aspected_by = aspects_on_sign(signs, p["sign_index"], exclude=planet)
    if JUPITER in aspected_by:
        score += 0.3
    score -= 0.2 * len([a for a in aspected_by if a in (SATURN, MARS)])
    if RAHU in aspected_by:
        score -= 0.1
    if aspected_by:
        notes.append("aspected by " + ", ".join(aspected_by))
    owned = [h for h in range(1, 13) if SIGN_LORDS[(lagna_sign + h - 1) % 12] == planet]
    return {
        "planet": planet, "house": house, "sign": p["sign"], "owns": owned, "dignity": dig, "d9_dignity": d9,
        "retrograde": bool(p.get("retrograde")) and planet not in (RAHU, KETU), "combust": bool(p.get("combust")),
        "aspected_by": aspected_by, "vimshopaka": vb,
        # centred on the typical score for this planet (see calibration.py)
        "score": round(max(-3.0, min(3.0, score - calibration.PLANET_MEAN.get(planet, 0.0))), 2), "notes": notes,
    }


def band(score: float) -> str:
    if score >= 1.5:
        return "very strong"
    if score >= 0.6:
        return "strong"
    if score > -0.6:
        return "middling"
    if score > -1.5:
        return "weak"
    return "very weak"


def house_condition(h: int, natal: dict, conds: dict[str, dict]) -> dict:
    """Strength of a house: its lord, occupants, aspects and Sarvashtakavarga."""
    lagna_sign = natal["lagna"]["sign_index"]
    sign = (lagna_sign + h - 1) % 12
    lord = SIGN_LORDS[sign]
    signs = {k: v["sign_index"] for k, v in natal["planets"].items()}
    occupants = [p for p in PLANETS if signs[p] == sign]
    aspected_by = aspects_on_sign(signs, sign)
    sav = natal["ashtakavarga"]["sav"][sign]
    lord_c = conds[lord]
    score = 0.6 * lord_c["score"]
    nb = " but cancelled (neecha bhanga)" if lord_c["dignity"] == "debilitated" and natal["planets"][lord].get("neechabhanga") else ""
    notes = [f"lord {lord} is {band(lord_c['score'])} ({lord_c['dignity']}{nb}, {ordinal(lord_c['house'])} house)"]
    for o in occupants:
        good_here = o in NATURAL_BENEFICS or h in UPACHAYA
        score += 0.3 if good_here else -0.3
        notes.append(f"{o} occupies it" + (" (helps)" if good_here else " (pressure)"))
    if JUPITER in aspected_by:
        score += 0.4
        notes.append("Jupiter aspects it (protection)")
    for m in (SATURN, MARS, RAHU):
        if m in aspected_by and h not in UPACHAYA:
            score -= 0.25
            notes.append(f"{m} aspects it (strain)")
    if sav >= 30:
        score += 0.5
        notes.append(f"SAV {sav} bindus (well supported)")
    elif sav < 25:
        score -= 0.5
        notes.append(f"SAV {sav} bindus (thin support)")
    else:
        notes.append(f"SAV {sav} bindus (average)")
    lord_house = natal["planets"][lord]["house"]
    rel_house = (lord_house - h) % 12 + 1  # lord's placement counted from the house itself
    if rel_house in (6, 8, 12):
        score -= 0.4
        notes.append(f"its lord sits {ordinal(rel_house)} from it (the matter is weakened)")
    elif rel_house in (1, 4, 5, 7, 9, 10):
        score += 0.2
    score -= calibration.HOUSE_MEAN.get(h, 0.0)  # centred on the typical score for this house
    return {"house": h, "sign": SIGNS[sign], "lord": lord, "occupants": occupants, "aspected_by": aspected_by,
            "sav": sav, "score": round(max(-3.0, min(3.0, score)), 2), "band": band(score), "notes": notes}
