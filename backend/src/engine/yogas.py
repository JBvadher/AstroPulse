"""A curated set of classical yogas that bear on everyday questions.

Each yoga returns a dict {name, planets, effect, topics, quality} when present.
Rules follow BPHS / Phaladeepika / Saravali in their most widely used form:

* Gaja Kesari: Jupiter in a kendra from the Moon (Jupiter not debilitated or combust).
* Budha-Aditya: Sun and Mercury in one sign, Mercury not combust within 3°.
* Saraswati: Jupiter, Venus and Mercury all in kendras, trikonas or the 2nd, Jupiter in own/exalted/friend's sign.
* Pancha Mahapurusha: Mars, Mercury, Jupiter, Venus or Saturn in own sign or exaltation in a kendra from the Lagna.
* Raja yoga: lords of a kendra and a trikona together, in mutual aspect or exchanging signs.
* Dhana yoga: lords of 2/11 linked with lords of 5/9 (conjunction, aspect or exchange).
* Viparita raja yoga: lords of 6, 8 or 12 placed in 6, 8 or 12.
* Parivartana: two lords in each other's signs.
* Chandra-Mangala: Moon and Mars together.
* Adhi yoga: natural benefics in the 6th, 7th and 8th from the Moon.
* Amala: a natural benefic in the 10th from the Lagna or the Moon.
* Lakshmi: 9th lord in own/exalted sign in a kendra or trikona and a strong Lagna lord.
* Kemadruma: no planet (other than the Sun and nodes) in the 2nd or 12th from the Moon, and none in a kendra from the Lagna or Moon.
* Shakata: Moon in the 6th, 8th or 12th from Jupiter (cancelled if the Moon is in a kendra from the Lagna).
* Guru-Chandala: Jupiter with Rahu or Ketu in one sign.
* Grahan (eclipse) yoga: Sun or Moon with Rahu or Ketu in one sign.
"""
from __future__ import annotations

from .constants import (
    JUPITER, KETU, MARS, MERCURY, MOON, NATURAL_BENEFICS, PLANETS, RAHU, SATURN, SEVEN_PLANETS, SIGN_LORDS, SUN,
    VENUS,
)
from .strength import aspects_on_sign, house_of

MAHAPURUSHA = {MARS: "Ruchaka", MERCURY: "Bhadra", JUPITER: "Hamsa", VENUS: "Malavya", SATURN: "Sasa"}


def _lord(lagna: int, h: int) -> str:
    return SIGN_LORDS[(lagna + h - 1) % 12]


def _linked(a: str, b: str, signs: dict[str, int]) -> str | None:
    if a == b:
        return None
    if signs[a] == signs[b]:
        return "conjunct"
    if a in aspects_on_sign({a: signs[a]}, signs[b]) and b in aspects_on_sign({b: signs[b]}, signs[a]):
        return "mutual aspect"
    if SIGN_LORDS[signs[a]] == b and SIGN_LORDS[signs[b]] == a:
        return "sign exchange"
    return None


def find_yogas(natal: dict) -> list[dict]:
    P = natal["planets"]
    lagna = natal["lagna"]["sign_index"]
    signs = {p: P[p]["sign_index"] for p in PLANETS}
    house = {p: P[p]["house"] for p in PLANETS}
    moon = signs[MOON]
    out: list[dict] = []

    def add(name, planets, effect, topics, quality="supportive"):
        out.append({"name": name, "planets": planets, "effect": effect, "topics": topics, "quality": quality})

    if house_of(signs[JUPITER], moon) in (1, 4, 7, 10) and P[JUPITER]["dignity"] != "debilitated" and not P[JUPITER].get("combust"):
        add("Gaja Kesari yoga", [JUPITER, MOON], "wisdom, reputation and help from the wise; recovers from setbacks",
            ["exam", "education", "career", "general", "litigation"])
    if signs[SUN] == signs[MERCURY]:
        sep = abs((P[SUN]["longitude"] - P[MERCURY]["longitude"] + 180) % 360 - 180)
        if sep > 3:
            add("Budha-Aditya yoga", [SUN, MERCURY], "sharp intellect, articulate; good for exams and analysis",
                ["exam", "education", "career", "business"])
    good_h = {1, 2, 4, 5, 7, 9, 10}
    if all(house[p] in good_h for p in (JUPITER, VENUS, MERCURY)) and P[JUPITER]["dignity"] in (
            "exalted", "own", "moolatrikona", "friend"):
        add("Saraswati yoga", [JUPITER, VENUS, MERCURY], "learning, eloquence and skill in the arts and sciences",
            ["exam", "education"])
    for p, name in MAHAPURUSHA.items():
        if house[p] in (1, 4, 7, 10) and P[p]["dignity"] in ("own", "exalted", "moolatrikona"):
            add(f"{name} yoga (Pancha Mahapurusha)", [p], f"a powerful {p}: its significations rise to prominence",
                ["general", "career", "business"])
    kendra_lords = {_lord(lagna, h) for h in (1, 4, 7, 10)}
    trikona_lords = {_lord(lagna, h) for h in (1, 5, 9)}
    seen = set()
    for a in kendra_lords:
        for b in trikona_lords:
            if a == b or frozenset((a, b)) in seen:
                continue
            how = _linked(a, b, signs)
            if how:
                seen.add(frozenset((a, b)))
                add("Raja yoga", [a, b], f"kendra lord and trikona lord {how}: status, success, authority",
                    ["career", "business", "general", "litigation", "exam"])
    wealth = {_lord(lagna, h) for h in (2, 11)}
    luck = {_lord(lagna, h) for h in (5, 9)}
    seen = set()
    for a in wealth:
        for b in luck:
            if a == b or frozenset((a, b)) in seen:
                continue
            how = _linked(a, b, signs)
            if how:
                seen.add(frozenset((a, b)))
                add("Dhana yoga", [a, b], f"wealth lord and fortune lord {how}: earning capacity",
                    ["money", "business", "investment", "partnership"])
    for h in (6, 8, 12):
        l = _lord(lagna, h)
        if house[l] in (6, 8, 12) and l in SEVEN_PLANETS:
            add("Viparita raja yoga", [l], f"lord of the {h}th placed in the {house[l]}th: rise through adversity, "
                "wins against competitors", ["litigation", "competitive_exam", "health", "career"])
    for i, a in enumerate(SEVEN_PLANETS):
        for b in SEVEN_PLANETS[i + 1:]:
            if SIGN_LORDS[signs[a]] == b and SIGN_LORDS[signs[b]] == a:
                add("Parivartana yoga", [a, b], f"{a} and {b} exchange signs: their houses ({house[a]} and {house[b]}) "
                    "work as one", ["general"])
    if signs[MOON] == signs[MARS]:
        add("Chandra-Mangala yoga", [MOON, MARS], "earning through enterprise and drive", ["money", "business"])
    adhi = [p for p in (MERCURY, JUPITER, VENUS) if house_of(signs[p], moon) in (6, 7, 8)]
    if len(adhi) >= 2:
        add("Adhi yoga", adhi, "leadership and success; enemies are overcome", ["career", "litigation", "general"])
    for ref, label in ((lagna, "Lagna"), (moon, "Moon")):
        ben = [p for p in (JUPITER, VENUS, MERCURY) if house_of(signs[p], ref) == 10]
        if ben:
            add("Amala yoga", ben, f"a benefic in the 10th from the {label}: clean reputation, lasting good name",
                ["career", "business"])
            break
    l9 = _lord(lagna, 9)
    if P[l9]["dignity"] in ("own", "exalted", "moolatrikona") and house[l9] in (1, 4, 5, 7, 9, 10):
        add("Lakshmi yoga", [l9], "fortune and prosperity", ["money", "general"])
    flank = [p for p in (MARS, MERCURY, JUPITER, VENUS, SATURN) if house_of(signs[p], moon) in (2, 12)]
    kendra_any = [p for p in (MARS, MERCURY, JUPITER, VENUS, SATURN)
                  if house_of(signs[p], moon) in (1, 4, 7, 10) or house[p] in (1, 4, 7, 10)]
    if not flank and not kendra_any:
        add("Kemadruma yoga", [MOON], "a lonely Moon: periods of isolation and worry; needs support systems",
            ["general", "health"], "challenging")
    if house_of(moon, signs[JUPITER]) in (6, 8, 12) and house[MOON] not in (1, 4, 7, 10):
        add("Shakata yoga", [MOON, JUPITER], "fortunes rise and fall like a cart wheel; results come in cycles",
            ["money", "career"], "challenging")
    for node in (RAHU, KETU):
        if signs[JUPITER] == signs[node]:
            add("Guru-Chandala yoga", [JUPITER, node], "judgment and advisers can mislead; verify counsel and contracts",
                ["partnership", "business", "education", "general"], "challenging")
        for lum in (SUN, MOON):
            if signs[lum] == signs[node]:
                add("Grahan (eclipse) yoga", [lum, node], f"{lum} eclipsed by {node}: confidence or peace of mind "
                    "fluctuates", ["general", "health"], "challenging")
    return out


def benefic(p: str) -> bool:
    return p in NATURAL_BENEFICS
