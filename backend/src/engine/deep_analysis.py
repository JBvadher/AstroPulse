"""Deeper, chart-specific analysis blocks for each transit event.

Each block is {"title": str, "items": [str, ...]} and is appended to the
deterministic report as `deep`. The rules are the classical transit toolkit:

* Gochara from the natal Moon with Vedha (obstruction) and Vipareeta Vedha
  (Phaladeepika, Gochara chapter; the standard Vedha pairs below).
* Tara Bala: the transit nakshatra counted from the Janma nakshatra.
* Murti Nirnaya for sign ingresses: the transit Moon's house from the natal
  Moon at the moment of ingress (1/6/11 gold, 2/5/9 silver, 3/7/10 copper,
  4/8/12 iron), as used in Indian panchangas.
* Graha drishti cast by the transiting planet onto natal houses and planets.
* Double transit of Jupiter and Saturn onto the activated house.
* Dasha linkage, the dispositor chain, and the planet's natal promise.
* A primer on what this type of event means and how long it lasts.
"""
from __future__ import annotations

from . import ephemeris as eph
from .constants import (
    GRAHA_DRISHTI, HOUSE_THEMES, JUPITER, KETU, MERCURY, MOON, NAKSHATRA_SPAN, NAKSHATRAS, NATURAL_ENEMIES,
    NATURAL_FRIENDS, PLANETS, RAHU, SATURN, SIGN_LORDS, SIGNS, SUN,
)
from .jyotish_core import active_dasha, house_from, sign_of
from .transit_scanner import ordinal

# favourable house from Moon -> its Vedha house (a planet there obstructs the good result)
VEDHA = {
    SUN: {3: 9, 6: 12, 10: 4, 11: 5},
    MOON: {1: 5, 3: 9, 6: 12, 7: 2, 10: 4, 11: 8},
    "Mars": {3: 12, 6: 9, 11: 5},
    MERCURY: {2: 5, 4: 3, 6: 9, 8: 1, 10: 8, 11: 12},
    JUPITER: {2: 12, 5: 4, 7: 3, 9: 10, 11: 8},
    "Venus": {1: 8, 2: 7, 3: 1, 4: 10, 5: 9, 8: 5, 9: 11, 11: 3, 12: 6},
    SATURN: {3: 12, 6: 9, 11: 5},
    RAHU: {3: 12, 6: 9, 11: 5},
    KETU: {3: 12, 6: 9, 11: 5},
}
NO_VEDHA_PAIRS = {frozenset({SUN, SATURN}), frozenset({MOON, MERCURY})}  # father-son pairs don't obstruct each other

TARAS = [
    ("Janma", "mixed: the body and mind are touched directly; results are personal and felt strongly"),
    ("Sampat", "favourable: wealth and gains"),
    ("Vipat", "unfavourable: obstacles, losses, accidents of carelessness"),
    ("Kshema", "favourable: wellbeing and security"),
    ("Pratyak", "unfavourable: opposition and frustration"),
    ("Sadhaka", "favourable: achievement and success in effort"),
    ("Naidhana", "most unfavourable: danger and depletion; be conservative"),
    ("Mitra", "favourable: friendly support"),
    ("Parama Mitra", "very favourable: strong support and good fortune"),
]

MURTI = {1: "Swarna (gold)", 6: "Swarna (gold)", 11: "Swarna (gold)", 2: "Rajata (silver)", 5: "Rajata (silver)",
         9: "Rajata (silver)", 3: "Tamra (copper)", 7: "Tamra (copper)", 10: "Tamra (copper)", 4: "Loha (iron)",
         8: "Loha (iron)", 12: "Loha (iron)"}
MURTI_MEANING = {"Swarna": "excellent; the transit delivers its best", "Rajata": "good; steady benefits",
                 "Tamra": "average; results depend on effort", "Loha": "difficult; expect friction and expenses"}

SIGN_STAY = {SUN: "about 30 days", MOON: "about 2¼ days", "Mars": "about 6–7 weeks (months if retrograde)",
             MERCURY: "about 3–4 weeks (up to 2 months around retrogression)", JUPITER: "about 12–13 months",
             "Venus": "about 4 weeks (up to 4 months around retrogression)", SATURN: "about 2½ years",
             RAHU: "about 18 months", KETU: "about 18 months"}

PRIMER = {
    "ingress": "A sign ingress changes the whole field a planet works through: new houses from your Lagna and Moon, "
               "a new dispositor and new Ashtakavarga scores. Results build over the first weeks and colour the whole stay.",
    "nakshatra_ingress": "A nakshatra change keeps the sign but shifts the planet's sub-ruler and Tara. Expect a change "
                         "in tone and timing within the same area of life rather than a new area.",
    "station": "A station is when a planet appears to stand still before reversing. Its effect is concentrated on the "
               "degree it stops at; matters it rules come to a decision point, and anything touching that degree is emphasised for weeks.",
    "combustion": "Combustion is when a planet is too close to the Sun to be visible. Its significations lose independence "
                  "and are overshadowed by authority or ego; when it emerges, those matters regain voice.",
    "graha_yuddha": "A planetary war is a very close conjunction of two true planets. The winner (northern latitude) "
                    "carries the day; the loser's significations struggle until they separate.",
    "eclipse": "Eclipses are the most potent lunations. They shake whatever house and natal points they fall on, often "
               "revealing hidden issues. Effects can show from a few weeks before to six months after, strongest when they hit natal points.",
    "lunation": "New and Full Moons reset and peak the monthly cycle. A New Moon starts things in its house; a Full Moon "
                "brings culmination and visibility to the opposite houses.",
    "gandanta": "Gandanta is the knot where a water sign meets a fire sign. Planets here are unsettled; matters they "
                "signify pass through a confusing transition before clarity.",
    "kakshya": "Each sign is split into eight Kakshyas. When the lord of the current slice gave a bindu in your chart, "
               "the planet delivers; when it didn't, the same transit feels flat or obstructed for those days.",
    "conjunction": "A transit conjunction to a natal planet activates everything that planet means and rules in your chart, "
                   "with the transiting planet's flavour.",
    "aspect": "A transit aspect to a natal point acts like a quieter conjunction: the natal planet's matters are stirred by the transiting planet.",
    "return": "A return is when a planet comes back to its own natal degree, starting a new cycle of what it signifies for you.",
    "dasha_change": "A Dasha change is the biggest timing switch in Vedic astrology: the new lord's natal promise becomes "
                    "the main theme of the coming period, and transits are read through it.",
}


def _tara(janma_idx: int, nak_idx: int) -> tuple[int, str, str]:
    n = (nak_idx - janma_idx) % 27
    name, meaning = TARAS[n % 9]
    return n + 1, name, meaning


def _relation(a: str, b: str) -> str:
    if a == b:
        return "the same planet"
    if b in NATURAL_FRIENDS.get(a, set()):
        return "a natural friend"
    if b in NATURAL_ENEMIES.get(a, set()):
        return "a natural enemy"
    return "neutral"


def _positions(jd: float, ayanamsa: str) -> dict[str, float]:
    return {p: eph.position(jd, p, ayanamsa)[0] for p in PLANETS}


def deep_blocks(event, natal: dict) -> list[dict]:
    ctx = event.details.get("context") or {}
    planet = event.planet
    ay = natal.get("ayanamsa", "lahiri")
    when = event.exact_dt
    jd = eph.jd_from_datetime(when)
    try:
        sky = _positions(jd, ay)
    except Exception:  # noqa: BLE001 - analysis is optional, never block the alert
        return []
    lagna = natal["lagna"]["sign_index"]
    moon_sign = natal["moon_sign_index"]
    natal_p = natal["planets"]
    blocks: list[dict] = []
    tlon = sky.get(planet) if planet in sky else None
    if tlon is not None and event.type in ("ingress", "nakshatra_ingress"):
        # at the exact instant the planet sits on the boundary; read it just after the crossing
        moved = eph.position(jd + (-0.05 if eph.position(jd, planet, ay)[2] < 0 else 0.05), planet, ay)[0]
        tlon = moved
    tsign = sign_of(tlon) if tlon is not None else None
    if ctx.get("sign") in SIGNS:
        tsign = SIGNS.index(ctx["sign"])

    # 1. Moon-based checks
    moon_items = []
    if tsign is not None and planet in VEDHA:
        hm = house_from(tsign, moon_sign)
        good = VEDHA[planet]
        blockers = []
        if hm in good:
            vh = good[hm]
            blockers = [q for q, lon in sky.items() if q != planet and house_from(sign_of(lon), moon_sign) == vh
                        and frozenset({q, planet}) not in NO_VEDHA_PAIRS]
            moon_items.append(f"Gochara: {planet} in the {ordinal(hm)} from your Moon is classically favourable.")
            moon_items.append(f"Vedha check: its obstruction point is the {ordinal(vh)} from Moon; "
                              + (f"{', '.join(blockers)} {'is' if len(blockers) == 1 else 'are'} there now, so the good result is "
                                 "blocked or diluted until they move." if blockers else "no planet occupies it, so the good result is free to manifest."))
        else:
            inverse = {v: k for k, v in good.items()}
            moon_items.append(f"Gochara: {planet} in the {ordinal(hm)} from your Moon is classically unfavourable.")
            if hm in inverse:
                gh = inverse[hm]
                saviours = [q for q, lon in sky.items() if q != planet and house_from(sign_of(lon), moon_sign) == gh
                            and frozenset({q, planet}) not in NO_VEDHA_PAIRS]
                moon_items.append(f"Vipareeta Vedha: a planet in the {ordinal(gh)} from Moon would cancel this difficulty; "
                                  + (f"{', '.join(saviours)} {'is' if len(saviours) == 1 else 'are'} there, so much of the harm is neutralised."
                                     if saviours else "none is there now, so the difficulty stands."))
    if tlon is not None:
        janma = int(natal_p[MOON]["longitude"] // NAKSHATRA_SPAN)
        nak = int(tlon // NAKSHATRA_SPAN)
        num, name, meaning = _tara(janma, nak)
        moon_items.append(f"Tara Bala: {NAKSHATRAS[nak]} is the {ordinal(num)} nakshatra from your Janma nakshatra "
                          f"{NAKSHATRAS[janma]}, which is {name} Tara, {meaning}.")
    if event.type == "ingress":
        mh = house_from(sign_of(sky[MOON]), moon_sign)
        murti = MURTI[mh]
        moon_items.append(f"Murti Nirnaya: at the moment of ingress the Moon is in the {ordinal(mh)} from your natal Moon, so this "
                          f"transit enters on a {murti} murti, {MURTI_MEANING[murti.split()[0]]}.")
    if moon_items:
        blocks.append({"title": "Moon-based checks: Gochara, Vedha, Tara Bala", "items": moon_items})

    # 2. Aspects cast by the transiting planet
    if tsign is not None and planet in GRAHA_DRISHTI:
        items = []
        for n in GRAHA_DRISHTI[planet]:
            s = (tsign + n - 1) % 12
            h = house_from(s, lagna)
            occupants = [q for q, v in natal_p.items() if v["sign_index"] == s]
            items.append(f"{ordinal(n)} aspect on {SIGNS[s]}, your {ordinal(h)} house ({HOUSE_THEMES[h].split(',')[0]}, "
                         f"{', '.join(HOUSE_THEMES[h].split(', ')[1:3])})"
                         + (f", touching natal {', '.join(occupants)}." if occupants else "."))
        blocks.append({"title": f"Where {planet} looks from here (graha drishti)", "items": items})

    # 3. Double transit of Jupiter and Saturn
    def influenced(p: str) -> set[int]:
        s = sign_of(sky[p])
        return {s} | {(s + n - 1) % 12 for n in GRAHA_DRISHTI[p]}
    both = influenced(JUPITER) & influenced(SATURN)
    dt_items = []
    if tsign is not None:
        for ref, label in ((lagna, "Lagna"), (moon_sign, "Moon")):
            hs = sorted(house_from(s, ref) for s in both)
            hit = house_from(tsign, ref) in hs
            dt_items.append(f"From your {label}, Jupiter and Saturn both influence houses {', '.join(map(str, hs)) or 'none'}"
                            + (f"; this event's house ({ordinal(house_from(tsign, ref))}) is one of them, so the matter is strongly ready to manifest."
                               if hit else "; this event's house is not among them, so expect gradual rather than landmark results."))
    if dt_items:
        blocks.append({"title": "Double transit (Jupiter + Saturn)", "items": dt_items})

    # 4. Dasha linkage
    ad = active_dasha(natal["dashas"], when)
    d_items = []
    for level in ("mahadasha", "antardasha", "pratyantardasha"):
        lord = (ad.get(level) or {}).get("lord")
        if not lord:
            continue
        rel = _relation(lord, planet)
        line = f"{level.title()} lord {lord}: {planet} is {rel} to it"
        if lord in natal_p and tsign is not None:
            lh = house_from(tsign, natal_p[lord]["sign_index"])
            if lh == 1:
                line += f", and is transiting over {lord}'s natal sign, directly triggering the running period"
            elif lh in (5, 7, 9):
                line += f", and is {ordinal(lh)} from natal {lord}, linking to it by trine/opposition"
            owned = natal["functional_nature"].get(lord, {}).get("houses_owned", [])
            th = house_from(tsign, lagna)
            if th in owned:
                line += f"; it is also passing through house {th}, which {lord} rules"
        d_items.append(line + ".")
    if d_items:
        d_items.append("Transits deliver mostly what the running Dasha lords promise: the closer the link above, the more concrete the event.")
        blocks.append({"title": "Dasha linkage", "items": d_items})

    # 5. Natal promise and dispositor chain
    np_ = natal_p.get(planet)
    p_items = []
    if np_:
        p_items.append(f"Natal {planet}: {np_['formatted']} in your {ordinal(np_['house'])} house, {np_['dignity']}"
                       f"{', retrograde' if np_.get('retrograde') and planet not in (RAHU, KETU) else ''}"
                       f"{', combust' if np_.get('combust') else ''}{', Vargottama' if np_.get('vargottama') else ''}"
                       f"; in D9 {np_['d9_sign']} ({np_.get('d9_dignity', 'n/a')}). A strong natal planet gives good results even "
                       "from difficult transit houses; a weak one struggles even from good ones.")
    if tsign is not None:
        disp = SIGN_LORDS[tsign]
        dn = natal_p.get(disp)
        if dn:
            p_items.append(f"Dispositor: {SIGNS[tsign]} is ruled by {disp}, natally in your {ordinal(dn['house'])} house "
                           f"({dn['dignity']}). The transit's results are routed through {disp}'s condition and the "
                           f"{ordinal(dn['house'])} house matters.")
        occupants = [q for q, v in natal_p.items() if v["sign_index"] == tsign and q != planet]
        if occupants:
            p_items.append(f"Natal {', '.join(occupants)} sit in {SIGNS[tsign]}: {planet} passes over them during this stay, "
                           "activating their significations one by one.")
    if p_items:
        blocks.append({"title": "Natal promise and dispositor", "items": p_items})

    # 6. Primer and duration
    kind = event.type
    primer = []
    if kind in PRIMER:
        primer.append(PRIMER[kind])
    if planet in SIGN_STAY and kind in ("ingress", "station", "nakshatra_ingress", "kakshya"):
        try:
            spd = eph.position(jd, planet, ay)[2]
            motion = "retrograde" if spd < 0 and planet not in (RAHU, KETU) else "direct"
            primer.append(f"{planet} usually stays in a sign {SIGN_STAY[planet]}; it is moving {motion} at "
                          f"{abs(spd):.3f}°/day at the peak.")
        except Exception:  # noqa: BLE001
            pass
    if ctx.get("sav") is not None:
        primer.append(f"Ashtakavarga read: SAV {ctx['sav']} in this sign "
                      f"({'well above' if ctx['sav'] >= 30 else 'above' if ctx['sav'] >= 28 else 'below' if ctx['sav'] < 25 else 'around'} "
                      "the 28 average). Combine this with the BAV score above: both high = reliably good, both low = reliably hard.")
    if primer:
        blocks.append({"title": "How to read this event", "items": primer})
    return blocks

