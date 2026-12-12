"""Question analysis: five independent pillars of evidence and their consensus.

1. Natal promise (Parashari): strength of the houses, lords and karakas of the
   matter, the relevant divisional charts and yogas. "What the chart allows."
2. KP natal: the sub lord of the matter's cusp read in four steps against the
   favourable and denial houses, plus supporting cusps. Checked for birth-time
   sensitivity, because a cusp sub lord can change within minutes.
3. Dasha on the date: Vimshottari Maha/Antar/Pratyantar/Sookshma lords and the
   houses they signify (KP) and rule (Parashari). "Whether the time is ripe."
4. Transit on the date: Moon's Tara and Chandra bala, Jupiter and Saturn on the
   matter's house (double transit), gochara with Vedha, Ashtakavarga bindus,
   key planets' combustion/retrogression, and the day's panchang.
5. Prashna: the KP horary chart for the moment of asking (or the 1-249 number
   the querent chose): cusp sub lord, the Moon, and ruling planets.

Every statement is emitted as an evidence item with an id so the written
answer can cite it and a checker can verify each claim against the chart.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from . import ephemeris as eph
from . import kp
from .constants import (
    DASHA_ORDER, DASHA_YEARS, GRAHA_DRISHTI, JUPITER, KETU, MARS, MERCURY, MOON, NAKSHATRAS, PLANETS, RAHU,
    REMEDIES, SATURN, SIGN_LORDS, SIGNS, SUN, VENUS,
)
from .deep_analysis import NO_VEDHA_PAIRS, VEDHA
from .jyotish_core import DASHA_YEAR_DAYS, active_dasha, fmt_lon
from .panchang import chandra_bala, panchang, tara_bala
from . import calibration
from .questions import TOPICS, Topic
from .strength import (band, compound_relations, graha_yuddha, house_condition, house_of, ordinal, planet_condition,
                       sign_dignity)
from .transit_scanner import GOCHARA_GOOD, sade_sati_status
from .vargas import VARGA_THEMES, varga_sign
from .yogas import find_yogas

PILLARS = ["natal", "kp", "dasha", "transit", "prashna"]
PILLAR_NAMES = {"natal": "Natal promise (Parashari)", "kp": "KP promise (cusp sub lord)",
                "dasha": "Dasha on the date", "transit": "Transits on the date", "prashna": "Prashna (moment of asking)"}
BASE_WEIGHTS = {"natal": 0.22, "kp": 0.18, "dasha": 0.25, "transit": 0.15, "prashna": 0.20}
LABELS = [(1.0, "Strongly favourable"), (0.4, "Favourable"), (-0.4, "Mixed"), (-1.0, "Unfavourable")]


def label_for(score: float) -> str:
    for th, name in LABELS:
        if score >= th:
            return name
    return "Strongly unfavourable"


PILLAR_SCALE = 0.8      # one population standard deviation reads as 0.8 (favourable starts at 0.4)
CONSENSUS_SCALE = 0.75  # same idea for the weighted consensus


def _calibrated(pillar: str, topic_key: str, raw: float) -> float:
    """Express a pillar relative to the same pillar for the same question across random charts and moments
    (engine/calibration.py), so that every pillar uses one scale and none leans yes by construction."""
    st = calibration.PILLAR_STATS.get(pillar, {}).get(topic_key)
    if not st:
        return _clip(raw)
    mean, sd = st
    return _clip((raw - mean) / max(sd, 0.05) * PILLAR_SCALE)


def _clip(x: float, lo: float = -2.0, hi: float = 2.0) -> float:
    return max(lo, min(hi, x))


class Evidence:
    def __init__(self):
        self.items: list[dict] = []
        self.counters: dict[str, int] = {}

    def add(self, pillar: str, text: str, direction: int = 0, weight: float = 1.0) -> str:
        prefix = {"natal": "N", "kp": "K", "dasha": "D", "transit": "T", "prashna": "P", "context": "C"}[pillar]
        self.counters[prefix] = self.counters.get(prefix, 0) + 1
        eid = f"{prefix}{self.counters[prefix]}"
        self.items.append({"id": eid, "pillar": pillar, "text": text, "direction": direction, "weight": weight})
        return eid


# --- dasha helpers --------------------------------------------------------------------------

def _subperiods(lord: str, start: datetime, years: float) -> list[tuple[str, datetime, datetime]]:
    out = []
    i0 = DASHA_ORDER.index(lord)
    t = start
    for k in range(9):
        sub = DASHA_ORDER[(i0 + k) % 9]
        yrs = years * DASHA_YEARS[sub] / 120.0
        end = t + timedelta(days=yrs * DASHA_YEAR_DAYS)
        out.append((sub, t, end))
        t = end
    return out


def dasha_chain(natal: dict, when: datetime) -> list[dict]:
    """MD, AD, PD and Sookshma lords running at `when`."""
    ad = active_dasha(natal["dashas"], when)
    chain = []
    for level, key in (("Mahadasha", "mahadasha"), ("Antardasha", "antardasha"), ("Pratyantardasha", "pratyantardasha")):
        if key in ad:
            chain.append({"level": level, **ad[key]})
    if len(chain) == 3:
        pd = chain[2]
        s, e = datetime.fromisoformat(pd["start"]), datetime.fromisoformat(pd["end"])
        yrs = (e - s).total_seconds() / 86400.0 / DASHA_YEAR_DAYS
        for sub, a, b in _subperiods(pd["lord"], s, yrs):
            if a <= when < b:
                chain.append({"level": "Sookshma", "lord": sub, "start": a.isoformat(), "end": b.isoformat()})
                break
    return chain


def iter_pratyantars(natal: dict, start: datetime, end: datetime):
    """Yield (md, ad, pd, pd_start, pd_end) for every PD overlapping [start, end)."""
    for md in natal["dashas"]["mahadashas"]:
        if datetime.fromisoformat(md["end"]) <= start or datetime.fromisoformat(md["start"]) >= end:
            continue
        for ad in md.get("sub", []):
            if datetime.fromisoformat(ad["end"]) <= start or datetime.fromisoformat(ad["start"]) >= end:
                continue
            for pd in ad.get("sub", []):
                a, b = datetime.fromisoformat(pd["start"]), datetime.fromisoformat(pd["end"])
                if b <= start or a >= end:
                    continue
                yield md["lord"], ad["lord"], pd["lord"], a, b


# --- the analysis ---------------------------------------------------------------------------

def _grade_houses(houses: dict[int, int] | list[int], topic: Topic) -> tuple[float, list[int], list[int]]:
    hs = houses if isinstance(houses, dict) else {h: 2 for h in houses}
    return kp._grade(hs, set(topic.yes), set(topic.deny))


def _parashari_link(planet: str, natal: dict, topic: Topic, houses=None) -> list[int]:
    """Houses among `houses` (default: the matter's Parashari houses) that the planet owns or occupies."""
    lagna = natal["lagna"]["sign_index"]
    owned = [h for h in range(1, 13) if SIGN_LORDS[(lagna + h - 1) % 12] == planet]
    linked = set(owned) | {natal["planets"][planet]["house"]}
    want = topic.houses if houses is None else houses
    return sorted(h for h in linked if h in want)


def analyse(natal: dict, question: str, topic_key: str, *, target: datetime | None = None,
            asked_at: datetime | None = None, place: tuple[float, float, str] | None = None,
            horary_number: int | None = None) -> dict:
    """Run all five pillars. `target` is the moment the question is about (exam day,
    signing day); `asked_at` the moment of asking; `place` (lat, lon, tz) of the querent."""
    topic = TOPICS.get(topic_key) or TOPICS["general"]
    birth = natal["birth"]
    tz = ZoneInfo(place[2] if place else birth["timezone"])
    lat, lon = (place[0], place[1]) if place else (float(birth["latitude"]), float(birth["longitude"]))
    asked_at = asked_at or datetime.now(timezone.utc)
    target_given = target is not None
    when = target or asked_at
    ev = Evidence()
    sens: list[str] = []
    sens_strong = False  # a sensitivity big enough to lower confidence (not every 5-10 minute flag is)
    shaky: set[str] = set()  # pillars that such a sensitivity makes unreliable
    P = natal["planets"]
    lagna_sign = natal["lagna"]["sign_index"]
    signs = {p: P[p]["sign_index"] for p in PLANETS}
    rel = compound_relations(signs)
    lat_by = {}
    jd_birth = float(birth["julian_day_ut"])
    for p in (MARS, MERCURY, JUPITER, VENUS, SATURN):
        lat_by[p] = eph.position(jd_birth, p, natal.get("ayanamsa", "lahiri"))[1]
    wars = graha_yuddha({p: P[p]["longitude"] for p in PLANETS}, lat_by)
    conds = {p: planet_condition(p, natal, rel, wars) for p in PLANETS}
    houses = {h: house_condition(h, natal, conds) for h in range(1, 13)}
    yogas = find_yogas(natal)
    pillars: dict[str, dict] = {}

    # ---------------------------------------------------------------- 1. natal promise
    ids = []
    main_h = topic.houses[0]
    hs_scores = []
    for i, h in enumerate(topic.houses):
        hc = houses[h]
        w = 0.4 if i == 0 else 0.6 / max(len(topic.houses) - 1, 1)
        hs_scores.append((hc["score"], w))
        ids.append(ev.add("natal", f"House {h} ({hc['sign']}): {band(hc['score'])}. " + "; ".join(hc["notes"]),
                          1 if hc["score"] > 0.3 else -1 if hc["score"] < -0.3 else 0, w))
    house_part = sum(s * w for s, w in hs_scores)
    k_scores = []
    for k in topic.karakas:
        c = conds[k]
        k_scores.append(c["score"])
        ids.append(ev.add("natal", f"Karaka {k}: {band(c['score'])}; " + "; ".join(c["notes"][:6]),
                          1 if c["score"] > 0.3 else -1 if c["score"] < -0.3 else 0, 0.5))
    karaka_part = sum(k_scores) / len(k_scores) if k_scores else 0.0
    yoga_part = 0.0
    for y in yogas:
        if topic.key in y["topics"] or (topic.key in ("competitive_exam",) and "exam" in y["topics"]):
            d = 1 if y["quality"] == "supportive" else -1
            yoga_part += 0.4 * d
            ids.append(ev.add("natal", f"{y['name']} ({', '.join(y['planets'])}): {y['effect']}", d, 0.4))
    varga_part = 0.0
    main_lord = SIGN_LORDS[(lagna_sign + main_h - 1) % 12]
    for n in topic.vargas:
        if n == 1:
            continue
        vl = varga_sign(natal["lagna"]["longitude"], n)
        parts = []
        sc = 0.0
        for p in dict.fromkeys([main_lord, *topic.karakas]):
            s = varga_sign(P[p]["longitude"], n)
            dig = sign_dignity(p, s, rel=rel)
            hv = house_of(s, vl)
            sc += {"exalted": 1, "own": 1, "moolatrikona": 1, "great friend": 0.5, "friend": 0.25,
                   "enemy": -0.25, "great enemy": -0.5, "debilitated": -1}.get(dig, 0)
            sc += 0.25 if hv in (1, 4, 5, 7, 9, 10) else -0.25 if hv in (6, 8, 12) else 0
            parts.append(f"{p} {dig} in {SIGNS[s]} ({ordinal(hv)} from D{n} Lagna)")
        varga_part += sc / max(len(parts), 1)
        ids.append(ev.add("natal", f"D{n} ({VARGA_THEMES.get(n, '')}): D{n} Lagna {SIGNS[vl]}; " + "; ".join(parts),
                          1 if sc > 0.2 else -1 if sc < -0.2 else 0, 0.5))
    natal_raw = (0.45 * house_part + 0.25 * karaka_part + 0.15 * _clip(yoga_part, -1, 1)
                 + 0.15 * _clip(varga_part, -1.5, 1.5) * 1.3)
    natal_score = _calibrated("natal", topic.key, natal_raw)
    pillars["natal"] = {"score": round(natal_score, 2), "evidence": ids}

    # ---------------------------------------------------------------- 2. KP natal
    ids = []
    kchart = kp.build(jd_birth, float(birth["latitude"]), float(birth["longitude"]))
    j = kp.judge_cusp(kchart, topic.kp_cusp, set(topic.yes), set(topic.deny))
    ids.append(ev.add("kp", f"KP natal: the {ordinal(topic.kp_cusp)} cusp at {fmt_lon(j['cusp']['longitude'])} (in the star "
                            f"of {j['cusp']['star_lord']}) has sub lord {j['csl']}. Favourable houses for this matter "
                            f"{sorted(topic.yes)}, denial houses {sorted(topic.deny)}.", 0, 0))
    seen_steps: set[str] = set()
    for st in j["steps"]:
        d = 1 if st["grade"] > 0.3 else -1 if st["grade"] < -0.3 else 0
        if st["planet"] in seen_steps:
            ids.append(ev.add("kp", f"{st['step']}: {st['planet']} again (already read above), so this step adds "
                                    "nothing new", 0, 0))
            continue
        seen_steps.add(st["planet"])
        ids.append(ev.add("kp", f"{st['step']}: {st['planet']} signifies houses {st['houses']} "
                                f"(favourable {st['yes'] or 'none'}, denial {st['deny'] or 'none'}): "
                                f"{kp.describe_significations(kchart, st['planet'])}", d, 0.5))
    for n in j["notes"]:
        ids.append(ev.add("kp", n, -1, 0.5))
    kp_score = j["score"]
    sup_scores = []
    for h in topic.kp_support:
        js = kp.judge_cusp(kchart, h, set(topic.yes), set(topic.deny))
        sup_scores.append(js["score"])
        ids.append(ev.add("kp", f"Supporting {ordinal(h)} cusp sub lord {js['csl']}: signifies "
                                f"{js['steps'][0]['houses']} -> grade {js['score']:+.1f}",
                          1 if js["score"] > 0.3 else -1 if js["score"] < -0.3 else 0, 0.3))
    if sup_scores:
        kp_score = 0.7 * kp_score + 0.3 * (sum(sup_scores) / len(sup_scores))
    sv = kp.sensitivity(jd_birth, float(birth["latitude"]), float(birth["longitude"]), topic.kp_cusp)
    kp_weight_factor = 1.0
    if sv["changes_at_minutes"] is not None:
        m = abs(sv["changes_at_minutes"])
        kp_weight_factor = 0.5 if m <= 4 else 0.75
        if m <= 4:
            sens_strong = True
            shaky.add("kp")
        msg = (f"Birth-time sensitive: the {ordinal(topic.kp_cusp)} cusp sub lord changes from {sv['sub_lord']} to "
               f"{sv['to']} if the true birth time is {m} min {'later' if sv['changes_at_minutes'] > 0 else 'earlier'}, "
               "so the natal KP verdict is "
               "held loosely and the Prashna chart counts more.")
        sens.append(msg)
        ids.append(ev.add("kp", msg, 0, 0))
    asc_deg = natal["lagna"]["degree_in_sign"]
    if asc_deg < 1.5 or asc_deg > 28.5:
        if asc_deg < 0.75 or asc_deg > 29.25:
            sens_strong = True
            shaky.update({"natal", "kp"})
        msg = (f"The Lagna is {asc_deg:.1f}° into {natal['lagna']['sign']}, close to a sign boundary: a birth-time "
               "error of a few minutes would change the rising sign and every house ruler.")
        sens.append(msg)
        ids.append(ev.add("natal", msg, 0, 0))
    pillars["kp"] = {"score": round(_clip(kp_score), 2), "evidence": ids, "csl": j["csl"]}

    # ---------------------------------------------------------------- 3. dasha on the date
    ids = []
    chain = dasha_chain(natal, when)
    lvl_w = {"Mahadasha": 0.2, "Antardasha": 0.35, "Pratyantardasha": 0.3, "Sookshma": 0.15}
    if not target_given:
        lvl_w = {"Mahadasha": 0.35, "Antardasha": 0.4, "Pratyantardasha": 0.2, "Sookshma": 0.05}
    d_score = 0.0
    for c in chain:
        lord = c["lord"]
        g, y, d = _grade_houses(kchart["significations"][lord], topic)
        plink = _parashari_link(lord, natal, topic)
        # a dasha lord that owns or occupies only the matter's denial houses works against it (BPHS: a lord
        # gives the results of the houses it rules and occupies)
        pdeny = [h for h in _parashari_link(lord, natal, topic, topic.deny) if h not in plink]
        fn = natal["functional_nature"].get(lord, {}).get("nature", "node")
        cond = conds[lord]["score"]
        s = 0.6 * g + (0.4 if plink else -0.3 if pdeny else 0) + 0.25 * _clip(cond, -2, 2)
        d_score += lvl_w[c["level"]] * _clip(s)
        end = datetime.fromisoformat(c["end"])
        ids.append(ev.add("dasha", f"{c['level']} {lord} ({c['start'][:10]} to {c['end'][:10]}): KP signifies houses "
                                   f"{list(kchart['significations'][lord])} (favourable {y or 'none'}, denial {d or 'none'}); "
                                   f"Parashari link to the matter's houses {plink or 'none'}"
                                   + (f", rules or occupies denial houses {pdeny}" if pdeny and not plink else "")
                                   + f"; functional nature {fn}; "
                                   f"natal strength {band(cond)}",
                          1 if s > 0.3 else -1 if s < -0.3 else 0, lvl_w[c["level"]]))
        if c["level"] in ("Antardasha", "Pratyantardasha") and abs((end - when).days) <= 10 and target_given:
            msg = (f"The {c['level']} of {lord} ends on {c['end'][:10]}, within 10 days of the date: a small change in "
                   "the dasha year length or ayanamsa could shift which period is running.")
            sens.append(msg)
            sens_strong = True
            shaky.add("dasha")
            ids.append(ev.add("dasha", msg, 0, 0))
    pillars["dasha"] = {"score": round(_calibrated("dasha" if target_given else "dasha_now", topic.key, d_score * 1.25), 2),
                        "evidence": ids, "chain": chain}

    # ---------------------------------------------------------------- 4. transits on the date
    ids = []
    ay = natal.get("ayanamsa", "lahiri")
    jd_t = eph.jd_from_datetime(when)
    tpos = {p: eph.position(jd_t, p, ay) for p in PLANETS}
    tsign = {p: int(tpos[p][0] // 30) for p in PLANETS}
    moon_sign = natal["moon_sign_index"]
    t_score = 0.0
    tb = tara_bala(P[MOON]["nakshatra"]["index"], min(int(tpos[MOON][0] * 27 // 360), 26))
    cb = chandra_bala(moon_sign, tsign[MOON])
    w_moon = 0.6 if target_given else 0.15
    s = (0.5 if tb["good"] else -0.5) + (0.5 if cb["good"] else -0.6 if cb["bad"] else 0)
    t_score += w_moon * s
    ids.append(ev.add("transit", f"Moon on {when.astimezone(tz).date()} in {NAKSHATRAS[min(int(tpos[MOON][0] * 27 // 360), 26)]} "
                                 f"({SIGNS[tsign[MOON]]}): Tara bala {tb['tara']} (#{tb['count']}, "
                                 f"{'good' if tb['good'] else 'weak'}); Chandra bala {ordinal(cb['house_from_moon'])} from natal Moon "
                                 f"({'good' if cb['good'] else 'bad' if cb['bad'] else 'neutral'})",
                      1 if s > 0.2 else -1 if s < -0.2 else 0, w_moon))
    main_sign = (lagna_sign + main_h - 1) % 12
    lord_sign = signs[main_lord]

    def touches(planet: str, target_sign: int) -> bool:
        return tsign[planet] == target_sign or any((tsign[planet] + h - 1) % 12 == target_sign for h in GRAHA_DRISHTI[planet])

    jt = touches(JUPITER, main_sign) or touches(JUPITER, lord_sign)
    st_ = touches(SATURN, main_sign) or touches(SATURN, lord_sign)
    dt = 0.6 if (jt and st_) else 0.25 if jt else 0.0
    t_score += 0.5 * dt
    ids.append(ev.add("transit", f"Double transit on house {main_h} ({SIGNS[main_sign]}) or its lord {main_lord} "
                                 f"({SIGNS[lord_sign]}): Jupiter {'touches' if jt else 'does not touch'} it from "
                                 f"{SIGNS[tsign[JUPITER]]}, Saturn {'touches' if st_ else 'does not touch'} it from "
                                 f"{SIGNS[tsign[SATURN]]}" + (" -> both activate the matter (classic trigger)" if jt and st_ else ""),
                      1 if dt > 0 else 0, 0.5))
    av = natal["ashtakavarga"]
    for p in dict.fromkeys([*topic.transit_focus, *[k for k in topic.karakas if k not in (RAHU, KETU)]]):
        if p == MOON:
            continue
        hm = house_of(tsign[p], moon_sign)
        hl = house_of(tsign[p], lagna_sign)
        good = hm in GOCHARA_GOOD.get(p, set())
        vedha = None
        if good and p in VEDHA and hm in VEDHA[p]:
            vh = VEDHA[p][hm]
            blockers = [q for q in PLANETS if q != p and house_of(tsign[q], moon_sign) == vh
                        and frozenset({p, q}) not in NO_VEDHA_PAIRS]
            if blockers:
                vedha = blockers
        bav = av["bav"][p][tsign[p]] if p in av["bav"] else None
        retro = tpos[p][2] < 0 and p not in (RAHU, KETU)
        sep_sun = abs((tpos[p][0] - tpos[SUN][0] + 180) % 360 - 180)
        combust = p not in (SUN, RAHU, KETU) and sep_sun <= {MERCURY: 14, VENUS: 10, MARS: 17, JUPITER: 11, SATURN: 15}.get(p, 0)
        s = (0.4 if good and not vedha else -0.3 if not good else 0.0)
        if bav is not None:
            s += 0.3 if bav >= 5 else -0.3 if bav <= 3 else 0
        # the transiting planet's own dignity colours its results (an exalted Jupiter helps even from a weak house)
        tdig = sign_dignity(p, tsign[p], deg=tpos[p][0] % 30) if p not in (RAHU, KETU) else None
        if tdig in ("exalted", "moolatrikona", "own"):
            s += 0.15
        elif tdig == "debilitated":
            s -= 0.15
        if retro:
            s -= 0.15
        if combust:
            s -= 0.25
        w = 0.35 if p in (JUPITER, SATURN) else 0.25
        t_score += w * s
        txt = (f"{p} transits {SIGNS[tsign[p]]}: {ordinal(hl)} from Lagna, {ordinal(hm)} from Moon "
               f"({'favourable' if good else 'unfavourable'} gochara"
               + (f", but obstructed by Vedha from {', '.join(vedha)}" if vedha else "") + ")"
               + (f"; {tdig} there" if tdig in ("exalted", "moolatrikona", "own", "debilitated") else "")
               + (f"; {bav}/8 bindus in its Ashtakavarga" if bav is not None else "")
               + ("; retrograde" if retro else "") + ("; combust" if combust else ""))
        ids.append(ev.add("transit", txt, 1 if s > 0.15 else -1 if s < -0.15 else 0, w))
    ss = sade_sati_status(natal, tsign[SATURN])
    if ss:
        t_score -= 0.15
        ids.append(ev.add("transit", f"{ss['phase']}: pressure and slower results; steady effort pays", -1, 0.3))
    pc = panchang(jd_t, lat, lon, tz, ay)
    pc_s = 0.0
    if target_given:
        pc_s += 0.3 if pc["nakshatra_class"] == topic.muhurta else 0.0
        pc_s -= 0.2 * len(pc["cautions"])
        t_score += 0.4 * pc_s
    ids.append(ev.add("transit", f"Panchang for {when.astimezone(tz).strftime('%a %d %b %Y')}: {pc['tithi']}, "
                                 f"{pc['nakshatra']} nakshatra ({pc['nakshatra_class']}: {pc['nakshatra_use']}), "
                                 f"{pc['yoga']} yoga, {pc['karana']} karana, {pc['vara']}"
                                 + (f". Rahu kaal {pc['rahu_kaal']['start'][11:16]} to {pc['rahu_kaal']['end'][11:16]}" if pc["rahu_kaal"] else "")
                                 + (". Cautions: " + "; ".join(pc["cautions"]) if pc["cautions"] else ""),
                      1 if pc_s > 0.1 else -1 if pc_s < -0.1 else 0, 0.3 if target_given else 0))
    pillars["transit"] = {"score": round(_calibrated("transit" if target_given else "transit_now", topic.key, t_score * 1.4), 2),
                          "evidence": ids, "panchang": pc}

    # ---------------------------------------------------------------- 5. prashna
    ids = []
    jd_ask = eph.jd_from_datetime(asked_at)
    if horary_number:
        hchart = kp.horary_chart(int(horary_number), jd_ask, lat, lon)
        seg = hchart["horary"]["segment"]
        ids.append(ev.add("prashna", f"KP horary number {horary_number}: Lagna fixed at {fmt_lon(seg['start'])} "
                                     f"({seg['sign']}, star {seg['star_lord']}, sub {seg['sub_lord']}); planets for "
                                     f"{asked_at.astimezone(tz).strftime('%d %b %Y %H:%M')} at the querent's place", 0, 0))
    else:
        hchart = kp.build(jd_ask, lat, lon)
        ids.append(ev.add("prashna", f"Time-based Prashna for the moment of asking, "
                                     f"{asked_at.astimezone(tz).strftime('%d %b %Y %H:%M')} ({place[2] if place else birth['timezone']})"
                                     f": Lagna {fmt_lon(hchart['cusps'][0]['longitude'])}"
                                     + ("" if place else "; cast for the birth place because the querent's current city "
                                        "was not given"), 0, 0))
    hj = kp.judge_cusp(hchart, topic.kp_cusp, set(topic.yes), set(topic.deny))
    for st in hj["steps"][:3]:
        d = 1 if st["grade"] > 0.3 else -1 if st["grade"] < -0.3 else 0
        ids.append(ev.add("prashna", f"Prashna {st['step']}: {st['planet']} signifies {st['houses']} "
                                     f"(favourable {st['yes'] or 'none'}, denial {st['deny'] or 'none'})", d, 0.5))
    for n in hj["notes"]:
        ids.append(ev.add("prashna", "Prashna: " + n, -1, 0.4))
    mg, my, md = _grade_houses(hchart["significations"][MOON], topic)
    ids.append(ev.add("prashna", f"Prashna Moon signifies {list(hchart['significations'][MOON])} (favourable {my or 'none'}, "
                                 f"denial {md or 'none'}): the Moon shows the querent's mind and the matter's flow",
                      1 if mg > 0.3 else -1 if mg < -0.3 else 0, 0.3))
    rp = kp.ruling_planets(jd_ask, lat, lon, tz)
    # a ruling planet confirms the matter only if it signifies the favourable houses more than the denial ones
    rp_grades = {p: _grade_houses(hchart["significations"][p], topic)[0] for p in rp["planets"]}
    fruitful = [p for p, g_ in rp_grades.items() if g_ > 0.3]
    adverse = [p for p, g_ in rp_grades.items() if g_ < -0.3]
    rp_s = _clip(0.25 * (len(fruitful) - len(adverse)), -0.6, 0.6)
    ids.append(ev.add("prashna", f"Ruling planets now: {', '.join(rp['planets'])}. Of these, {', '.join(fruitful) or 'none'} "
                                 f"signify the favourable houses more than the denial houses; {', '.join(adverse) or 'none'} "
                                 + ("leans" if len(adverse) == 1 else "lean") + " to denial"
                                 + (" (the ruling planets agree with the matter)" if len(fruitful) >= 2 and not adverse else ""),
                      1 if rp_s > 0.2 else -1 if rp_s < -0.2 else 0, 0.3))
    pr_score = _calibrated("prashna", topic.key, 0.65 * hj["score"] + 0.2 * mg + 0.3 * rp_s)
    pillars["prashna"] = {"score": round(pr_score, 2), "evidence": ids, "ruling_planets": rp["planets"],
                          "number": horary_number}

    # ---------------------------------------------------------------- consensus
    weights = dict(BASE_WEIGHTS)
    weights["kp"] *= kp_weight_factor
    if horary_number or kp_weight_factor < 1:
        weights["prashna"] += 0.08
    if target_given:
        weights["transit"] += 0.08
    tot = sum(weights.values())
    weights = {k: v / tot for k, v in weights.items()}
    score = sum(weights[k] * pillars[k]["score"] for k in PILLARS)
    if calibration.CONSENSUS_SD:
        score = _clip(score / calibration.CONSENSUS_SD * CONSENSUS_SCALE)
    lab = label_for(score)
    sign = 1 if score > 0.15 else -1 if score < -0.15 else 0
    agree = [k for k in PILLARS if (pillars[k]["score"] > 0.15 and sign > 0) or (pillars[k]["score"] < -0.15 and sign < 0)
             or (sign == 0 and abs(pillars[k]["score"]) <= 0.4)]
    strong_agree = (len(agree) >= 4 and abs(score) >= 0.6) or (len(agree) >= 3 and abs(score) >= 1.2)
    robust = not sens_strong
    if sens_strong:
        # a birth-time sensitivity lowers confidence unless the pillars it does not touch still agree on their own
        rest = [k for k in PILLARS if k not in shaky]
        wr = sum(weights[k] for k in rest)
        s_rest = sum(weights[k] * pillars[k]["score"] for k in rest) / wr if wr else 0.0
        robust = s_rest * score > 0 and abs(s_rest) >= 0.4
    conf = "high" if strong_agree and robust else "medium" if len(agree) >= 3 else "low"
    for k in PILLARS:
        pillars[k]["weight"] = round(weights[k], 3)
        pillars[k]["label"] = label_for(pillars[k]["score"])
        pillars[k]["name"] = PILLAR_NAMES[k]

    # ---------------------------------------------------------------- timing windows
    windows = []
    if topic.kind in ("timing", "yes_no") and not target_given:
        windows = timing_windows(natal, kchart, topic, asked_at, months=36)

    # ---------------------------------------------------------------- remedies
    remedies = []
    weak = [p for p in dict.fromkeys([main_lord, *topic.karakas]) if conds[p]["score"] <= -0.6]
    for c in chain[:2]:
        if conds[c["lord"]]["score"] <= -0.6 and c["lord"] not in weak:
            weak.append(c["lord"])
    for p in weak[:3]:
        r = REMEDIES.get(p)
        if r:
            remedies.append({"planet": p, "why": f"{p} is {band(conds[p]['score'])} and governs this matter", **r})

    return {
        "question": question, "topic": topic.key, "topic_label": topic.label, "kind": topic.kind,
        "rule_note": topic.rule_note, "target": when.astimezone(tz).isoformat() if target_given else None,
        "asked_at": asked_at.astimezone(tz).isoformat(), "place": {"lat": lat, "lon": lon, "tz": str(tz)},
        "evidence": ev.items, "pillars": pillars,
        "consensus": {"score": round(score, 2), "label": lab, "agreeing_pillars": agree, "confidence": conf},
        "sensitivities": sens, "timing_windows": windows, "remedies": remedies,
        "chart": {"lagna": natal["lagna"]["sign"], "moon": natal["moon_sign"],
                  "nakshatra": P[MOON]["nakshatra"]["name"], "kp_csl": j["csl"],
                  "dasha_now": [f"{c['level']} {c['lord']}" for c in dasha_chain(natal, asked_at)]},
    }


def timing_windows(natal: dict, kchart: dict, topic: Topic, start: datetime, months: int = 36, top: int = 4) -> list[dict]:
    """Rank the coming Pratyantardashas by how strongly their lords signify the
    favourable houses (KP) and whether Jupiter/Saturn activate the matter then."""
    end = start + timedelta(days=30.44 * months)
    ay = natal.get("ayanamsa", "lahiri")
    lagna_sign = natal["lagna"]["sign_index"]
    main_sign = (lagna_sign + topic.houses[0] - 1) % 12
    main_lord = SIGN_LORDS[main_sign]
    lord_sign = natal["planets"][main_lord]["sign_index"]
    rows = []
    for md, ad, pd, a, b in iter_pratyantars(natal, start, end):
        g_md = _grade_houses(kchart["significations"][md], topic)[0]
        g_ad = _grade_houses(kchart["significations"][ad], topic)[0]
        g_pd = _grade_houses(kchart["significations"][pd], topic)[0]
        mid = a + (b - a) / 2
        jd = eph.jd_from_datetime(max(mid, start))
        js = int(eph.position(jd, JUPITER, ay)[0] // 30)
        ss = int(eph.position(jd, SATURN, ay)[0] // 30)

        def touch(ps: int, planet: str) -> bool:
            return ps in (main_sign, lord_sign) or any((ps + h - 1) % 12 in (main_sign, lord_sign) for h in GRAHA_DRISHTI[planet])

        dt = (0.5 if touch(js, JUPITER) else 0) + (0.3 if touch(ss, SATURN) else 0)
        score = 0.25 * g_md + 0.4 * g_ad + 0.35 * g_pd + dt
        rows.append({"md": md, "ad": ad, "pd": pd, "start": max(a, start).date().isoformat(), "end": b.date().isoformat(),
                     "score": round(score, 2), "jupiter": SIGNS[js], "saturn": SIGNS[ss],
                     "double_transit": touch(js, JUPITER) and touch(ss, SATURN)})
    good = [r for r in rows if r["score"] >= 0.9]
    if len(good) < 2:
        # few clearly supportive periods: also offer the best moderate ones (never below 0.45), marked as such,
        # so a timing question gets the most likely windows rather than none
        extra = sorted((r for r in rows if 0.45 <= r["score"] < 0.9), key=lambda r: -r["score"])[: 2 - len(good)]
        good += extra
    # merge consecutive good PDs within the same AD
    merged: list[dict] = []
    for r in sorted(good, key=lambda r: r["start"]):
        if merged and merged[-1]["ad"] == r["ad"] and merged[-1]["md"] == r["md"] and merged[-1]["end"] >= r["start"]:
            merged[-1]["end"] = r["end"]
            merged[-1]["score"] = max(merged[-1]["score"], r["score"])
            merged[-1]["pds"].append(r["pd"])
            merged[-1]["double_transit"] = merged[-1]["double_transit"] or r["double_transit"]
        else:
            merged.append({**r, "pds": [r["pd"]]})
    merged.sort(key=lambda r: -r["score"])
    for r in merged:
        r["strength"] = "strong" if r["score"] >= 1.3 else "good" if r["score"] >= 0.9 else "moderate"
    return sorted(merged[:top], key=lambda r: r["start"])


def dossier(analysis: dict, natal: dict) -> str:
    """Compact, citation-ready text of the whole analysis for the language model."""
    a = analysis
    P = natal["planets"]
    lines = [
        f"QUESTION: {a['question']}",
        f"TOPIC: {a['topic_label']} ({a['topic']}); kind: {a['kind']}",
        f"RULE: {a['rule_note']}",
        f"DATE IN QUESTION: {a['target'][:16] if a['target'] else 'none given'}; ASKED AT: {a['asked_at'][:16]} "
        f"({a['place']['tz']})",
        "",
        "CHART: Lagna " + natal["lagna"]["formatted"] + f" ({natal['lagna']['sign']}), Moon {P[MOON]['formatted']} in "
        f"{P[MOON]['nakshatra']['name']} pada {P[MOON]['nakshatra']['pada']}. Running: " + ", ".join(a["chart"]["dasha_now"]),
        "PLANETS: " + "; ".join(f"{p} {P[p]['formatted']} H{P[p]['house']} {P[p]['dignity']}"
                                + (" R" if P[p]["retrograde"] and p not in (RAHU, KETU) else "")
                                + (" combust" if P[p].get("combust") else "") for p in PLANETS),
        "",
    ]
    for k in PILLARS:
        pl = a["pillars"][k]
        lines.append(f"== {pl['name']}: score {pl['score']:+.2f} ({pl['label']}), weight {pl['weight']:.2f}")
        for e in a["evidence"]:
            if e["pillar"] == k:
                mark = {1: "+", -1: "-", 0: "·"}[e["direction"]]
                lines.append(f"[{e['id']}] {mark} {e['text']}")
        lines.append("")
    c = a["consensus"]
    lines.append(f"== CONSENSUS: {c['label']} (score {c['score']:+.2f}); pillars agreeing: {', '.join(c['agreeing_pillars'])}; "
                 f"confidence {c['confidence']}")
    if a["sensitivities"]:
        lines.append("SENSITIVITIES: " + " | ".join(a["sensitivities"]))
    if not a["timing_windows"] and a["kind"] in ("timing", "yes_no") and not a["target"]:
        lines.append("TIMING WINDOWS: none in the next 36 months; no Pratyantardasha's lords signify the favourable "
                     "houses well enough. Say so plainly rather than inventing a date.")
    if a["timing_windows"]:
        lines.append("TIMING WINDOWS (Pratyantardashas whose lords signify the favourable houses; strong / good / moderate; "
                     "DT = Jupiter and Saturn both activate the house):")
        for w in a["timing_windows"]:
            pds = "/".join(w["pds"]) if len(w["pds"]) <= 3 else f"{w['pds'][0]} to {w['pds'][-1]} ({len(w['pds'])} sub-periods)"
            lines.append(f"  {w['start']} to {w['end']}: {w['md']}-{w['ad']}-{pds} score {w['score']:+.2f} "
                         f"({w.get('strength', 'good')})" + (" DT" if w["double_transit"] else ""))
    if a["remedies"]:
        lines.append("REMEDIES (traditional, for weak planets that govern the matter):")
        for r in a["remedies"]:
            lines.append(f"  {r['planet']}: {r['why']}. Mantra {r['mantra']}; day {r['day']}; give {r['daana']}; {r['practice']}")
    return "\n".join(lines)


__all__ = ["analyse", "dossier", "dasha_chain", "timing_windows", "label_for", "MOON", "SUN"]
