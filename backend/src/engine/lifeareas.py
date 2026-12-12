"""Deep life-area readings: career, money and love, computed from the whole chart.

Each reading layers several classical methods and shows its working:

Career  - profession significators from Parashari (10th house, its lord, occupants and aspects, the lord's dispositor
          and star lord), Varahamihira's rule (the Navamsa lord of the 10th lord from Lagna, Moon and Sun is the
          source of livelihood, Brihat Jataka ch. 10), Jaimini's Amatyakaraka, the Dasamsa (D10) and the KP 10th cusp
          sub lord; job vs business vs government vs foreign from the KP house groups; dated windows from the
          Vimshottari periods with Jupiter and Saturn transits.
Money   - wealth promise (2nd, 11th, 9th, 5th, 1st, wealth yogas), where income comes from (2nd and 11th lords,
          occupants, KP 11th cusp), when wealth matures (classical planetary maturity ages), earning windows,
          speculation and property aptitude (KP 5th and 4th cusps), Jupiter and Saturn gochara.
Love    - marriage promise (KP 7th cusp, 7th house, Venus, Jupiter, D9), windows for commitment, love vs arranged,
          how and where you meet (7th lord's house), partner profile (7th sign, occupants, Darakaraka, D9, Upapada),
          the partner's likely field (4th house = 10th from the 7th), Mangal dosha with its classical cancellations.

Everything is deterministic and explainable; the text is written for people who have not studied astrology.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone

from . import ephemeris as eph
from . import kp
from .constants import (
    GRAHA_DRISHTI, JUPITER, KETU, MARS, MERCURY, MOON, NATURAL_BENEFICS, PLANETS, RAHU, SATURN, SIGN_LORDS, SIGNS, SUN,
    VENUS,
)
from .prashna import _grade_houses, iter_pratyantars
from .questions import TOPICS
from .strength import (
    UPACHAYA, aspects_on_sign, band, compound_relations, graha_yuddha, house_condition, planet_condition,
)
from .yogas import find_yogas

SEVEN = [SUN, MOON, MARS, MERCURY, JUPITER, VENUS, SATURN]
ORD = {1: "1st", 2: "2nd", 3: "3rd", 21: "21st", 22: "22nd", 23: "23rd"}


def low(name: str) -> str:
    """Lower-case the first letter for use mid-sentence, keeping acronyms such as IT."""
    return name[:1].lower() + name[1:]


def nth(n: int) -> str:
    return ORD.get(n, f"{n}th")


def month(iso: str) -> str:
    return datetime.fromisoformat(iso[:10]).strftime("%b %Y")


def day(iso: str) -> str:
    return datetime.fromisoformat(iso[:10]).strftime("%d %b %Y").lstrip("0")


def cap(s: str) -> str:
    return s[:1].upper() + s[1:]


def and_join(items: list[str]) -> str:
    items = [i for i in items if i]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1] if items else ""


def span(w: dict) -> str:
    """'now to 6 Jan 2027' for a window already running, else '26 Jan 2028 to 24 Feb 2028'."""
    return f"now to {day(w['end'])}" if w.get("open_now") else f"{day(w['start'])} to {day(w['end'])}"


def pname(p: str) -> str:
    """'the Sun', 'Mars': the planet's name without its gloss."""
    return PLANET_WORD[p].split(" (")[0]


def houses_text(hs: list[int]) -> str:
    """'your 2nd (money), 6th (daily work) and 10th (career) houses'."""
    hs = list(hs)
    if not hs:
        return ""
    return "your " + and_join([f"{nth(h)} ({HOUSE_SHORT[h]})" for h in hs]) + (" houses" if len(hs) > 1 else " house")


PLANET_WORD = {
    SUN: "the Sun (authority, government, father)", MOON: "the Moon (mind, the public, care)",
    MARS: "Mars (energy, engineering, land)", MERCURY: "Mercury (intellect, trade, communication)",
    JUPITER: "Jupiter (wisdom, finance, teaching)", VENUS: "Venus (beauty, comfort, the arts)",
    SATURN: "Saturn (discipline, industry, long-term work)", RAHU: "Rahu (technology, the foreign, the unusual)",
    KETU: "Ketu (research, detail, the spiritual)",
}
HOUSE_WORD = {
    1: "self", 2: "money and family", 3: "effort and communication", 4: "home and property", 5: "creativity and children",
    6: "work, service and competition", 7: "partners and business", 8: "sudden change and hidden matters",
    9: "fortune and higher learning", 10: "career", 11: "gains and networks", 12: "foreign lands and expenses",
}
HOUSE_SHORT = {1: "self", 2: "money", 3: "effort", 4: "home", 5: "creativity", 6: "daily work", 7: "partners",
               8: "sudden change", 9: "fortune", 10: "career", 11: "gains", 12: "foreign lands and expenses"}
# what a chapter favours when it is not the time for the matter asked about
INSTEAD = {1: "personal goals and health", 2: "family and savings", 3: "new skills and side projects", 4: "home and family",
           5: "learning and creative work", 6: "daily routines and clearing debts", 7: "partnerships",
           8: "research and inner change", 9: "higher studies and travel", 10: "career and status",
           11: "friends and networks", 12: "travel abroad, a move or rest"}
DIGNITY_PLAIN = {"exalted": "exalted, at its very best", "moolatrikona": "in its favourite sign", "own": "in its own sign",
                 "great friend": "in a very friendly sign", "friend": "in a friendly sign", "neutral": "in a neutral sign",
                 "enemy": "in an unfriendly sign", "great enemy": "in a hostile sign", "debilitated": "in its weakest sign"}
STRENGTH_RANK = {"very strong": 4, "strong": 3, "good": 2, "moderate": 1, "modest": 0}
ELEMENT = {0: "fire", 4: "fire", 8: "fire", 1: "earth", 5: "earth", 9: "earth", 2: "air", 6: "air", 10: "air",
           3: "water", 7: "water", 11: "water"}
DIRECTION = {"fire": "east", "earth": "south", "air": "west", "water": "north"}
MATURITY = {JUPITER: 16, SUN: 22, MOON: 24, VENUS: 25, MARS: 28, MERCURY: 32, SATURN: 36, RAHU: 42, KETU: 48}

# --- profession catalogue: (name, planet weights, elements that suit it, example roles) -------------------------
PROFESSIONS = [
    ("Software, IT and data", {MERCURY: 1.0, RAHU: 0.9, KETU: 0.5, SATURN: 0.4, MARS: 0.4}, ("air", "earth"),
     "software engineer, data analyst, cloud or cyber-security specialist, IT consultant, product manager"),
    ("Engineering and technical work", {MARS: 1.0, SATURN: 0.6, RAHU: 0.5, MERCURY: 0.4, KETU: 0.4}, ("fire", "earth"),
     "mechanical, electrical, civil or electronics engineer, technician, manufacturing engineer"),
    ("Medicine and healthcare", {SUN: 0.7, MARS: 0.6, KETU: 0.6, JUPITER: 0.5, MOON: 0.5}, ("water", "fire"),
     "doctor, surgeon, dentist, pharmacist, nurse, physiotherapist, hospital administration"),
    ("Government and public administration", {SUN: 1.0, SATURN: 0.6, JUPITER: 0.4}, ("fire", "earth"),
     "civil services, public sector undertakings, government officer, public policy"),
    ("Law, justice and compliance", {JUPITER: 1.0, SATURN: 0.7, MERCURY: 0.4, SUN: 0.3}, ("air", "fire"),
     "lawyer, judge, legal adviser, company secretary, compliance officer"),
    ("Finance, banking and accounting", {JUPITER: 0.8, MERCURY: 0.8, VENUS: 0.5, SATURN: 0.3, MOON: 0.2}, ("earth", "water"),
     "chartered accountant, banker, financial analyst, investment adviser, insurance, auditor"),
    ("Business, trade and sales", {MERCURY: 1.0, VENUS: 0.4, MARS: 0.3, MOON: 0.3, RAHU: 0.4}, ("air", "earth"),
     "entrepreneur, trader, sales and business development, import-export, retail"),
    ("Teaching, research and academia", {JUPITER: 1.0, MERCURY: 0.6, KETU: 0.4, SATURN: 0.3}, ("fire", "water"),
     "teacher, professor, researcher, trainer, education counsellor"),
    ("Arts, design and entertainment", {VENUS: 1.0, MOON: 0.5, MERCURY: 0.4, RAHU: 0.4}, ("air", "water"),
     "designer, artist, musician, actor, photographer, film and animation"),
    ("Media, writing and marketing", {MERCURY: 1.0, MOON: 0.5, RAHU: 0.5, VENUS: 0.3}, ("air",),
     "journalist, writer, content creator, digital marketer, PR and advertising"),
    ("Hospitality, food and care", {MOON: 1.0, VENUS: 0.6, JUPITER: 0.3}, ("water", "earth"),
     "hotels and restaurants, catering, food business, travel and tourism, child or elder care"),
    ("Defence, police and security", {MARS: 1.0, SUN: 0.6, SATURN: 0.4, KETU: 0.3}, ("fire",),
     "armed forces, police, security services, fire and rescue"),
    ("Real estate, construction and infrastructure", {MARS: 0.8, SATURN: 0.8, VENUS: 0.3, MOON: 0.2}, ("earth",),
     "real estate, civil construction, architecture, infrastructure, land development"),
    ("Manufacturing, mining and heavy industry", {SATURN: 1.0, MARS: 0.6, RAHU: 0.3}, ("earth",),
     "factory and plant operations, mining, steel, oil and gas, logistics and supply chain"),
    ("Foreign, aviation and multinational work", {RAHU: 1.0, MOON: 0.3, SATURN: 0.3, VENUS: 0.2}, ("air", "water"),
     "multinational companies, aviation, shipping, import-export, working abroad"),
    ("Spiritual, healing and traditional sciences", {KETU: 1.0, JUPITER: 0.6, MOON: 0.3, SATURN: 0.2}, ("water", "fire"),
     "astrology, yoga, ayurveda, healing, priesthood, spiritual guidance"),
    ("Fashion, beauty and luxury", {VENUS: 1.0, MOON: 0.4, MERCURY: 0.2}, ("earth", "air"),
     "fashion, cosmetics, jewellery, luxury brands, interior decoration"),
    ("Sports and fitness", {MARS: 1.0, SUN: 0.4, RAHU: 0.2}, ("fire",),
     "athlete, coach, fitness trainer, sports management"),
    ("Politics and public leadership", {SUN: 0.8, RAHU: 0.6, MOON: 0.5, SATURN: 0.3}, ("fire", "air"),
     "politics, social leadership, union or community work, public relations"),
    ("Psychology, counselling and social work", {MOON: 0.8, JUPITER: 0.5, SATURN: 0.5, KETU: 0.4}, ("water",),
     "psychologist, counsellor, social worker, NGO and welfare work"),
    ("Investigation and analytics", {KETU: 0.8, SATURN: 0.5, MARS: 0.4, MERCURY: 0.4}, ("water", "earth"),
     "investigator, scientist, forensic or risk analyst, auditor, quality control"),
    ("Agriculture, environment and food production", {SATURN: 0.6, MOON: 0.6, VENUS: 0.4}, ("earth", "water"),
     "agriculture, dairy, horticulture, environment, food processing"),
]

INCOME_BY_HOUSE = {
    1: "your own skills and personal reputation", 2: "family wealth, savings, and work with money, food or speech",
    3: "your own initiative: media, communication, sales, short travel", 4: "property, land, vehicles or a home-based business",
    5: "investments, creative work, teaching or speculation", 6: "a salaried job, service, lending or competitive fields",
    7: "business, trade, partnerships, or through your spouse", 8: "insurance, inheritance, research, joint funds or sudden gains",
    9: "fortune, your father, teaching, law, or long-distance links", 10: "your career, position and salary",
    11: "networks, friends, elder siblings and steady gains", 12: "foreign sources, overseas work or institutions",
}
INCOME_BY_PLANET = {
    SUN: "government or authority roles", MOON: "public-facing work, liquids and everyday trade",
    MARS: "property, engineering and enterprise", MERCURY: "trade, communication and technology",
    JUPITER: "advisory, finance and teaching", VENUS: "luxury, arts, beauty and comfort goods",
    SATURN: "long-term assets, industry and steady labour", RAHU: "foreign links, technology and sudden gains",
    KETU: "research and unusual channels",
}
MEET_BY_HOUSE = {
    1: "through your own initiative; the partner may share your temperament",
    2: "through family, relatives or family friends", 3: "close to home: neighbours, siblings, short trips or messages and social media",
    4: "near home or through your mother's side, relatives or the community", 5: "through romance: studies, hobbies, creative or social circles",
    6: "at work, through colleagues, service or a hospital setting", 7: "directly and openly; a partner with a strong personality",
    8: "suddenly or unexpectedly, sometimes through a crisis or research work", 9: "through travel, higher studies, a teacher or a place of worship",
    10: "through your work or professional circles", 11: "through friends, social networks or elder siblings",
    12: "in a far-off place, abroad, online or in a retreat",
}
LOOKS = {
    SUN: "a dignified bearing and a strong presence", MOON: "a soft, pleasant face and a gentle manner",
    MARS: "an athletic build and sharp, energetic features", MERCURY: "a youthful, slim look and a lively face",
    JUPITER: "a well-built, dignified look and a kind face", VENUS: "an attractive, graceful look and good taste",
    SATURN: "a lean or tall frame and a serious, mature look", RAHU: "a striking, unconventional look",
    KETU: "a quiet, intense look, often slim",
}
NATURE = {
    SUN: "confident, principled and proud", MOON: "caring, emotional and family-minded", MARS: "energetic, bold and protective",
    MERCURY: "clever, talkative and youthful", JUPITER: "wise, ethical and generous", VENUS: "affectionate, artistic and charming",
    SATURN: "mature, dependable and hard-working", RAHU: "ambitious, unconventional and worldly", KETU: "private, spiritual and detached",
}
PARTNER_BY_SIGN = {
    "Aries": "energetic, direct and independent", "Taurus": "steady, loyal and comfort-loving",
    "Gemini": "witty, curious and talkative", "Cancer": "caring, protective and home-loving",
    "Leo": "warm, proud and generous", "Virgo": "thoughtful, practical and helpful", "Libra": "charming, fair and romantic",
    "Scorpio": "intense, loyal and private", "Sagittarius": "optimistic, adventurous and principled",
    "Capricorn": "responsible, ambitious and mature", "Aquarius": "original, friendly and independent",
    "Pisces": "gentle, intuitive and compassionate",
}


class Ctx:
    """Everything the readings share, computed once per chart."""

    def __init__(self, natal: dict, now: datetime | None = None):
        self.n = natal
        self.now = now or datetime.now(timezone.utc)
        self.P = natal["planets"]
        self.lagna = natal["lagna"]["sign_index"]
        self.moon = natal["planets"][MOON]["sign_index"]
        self.signs = {p: self.P[p]["sign_index"] for p in PLANETS}
        rel = compound_relations(self.signs)
        b = natal["birth"]
        jd = float(b["julian_day_ut"])
        ay = natal.get("ayanamsa", "lahiri")
        self.ay = ay
        lat_by = {p: eph.position(jd, p, ay)[1] for p in (MARS, MERCURY, JUPITER, VENUS, SATURN)}
        wars = graha_yuddha({p: self.P[p]["longitude"] for p in PLANETS}, lat_by)
        self.conds = {p: planet_condition(p, natal, rel, wars) for p in PLANETS}
        self.houses = {h: house_condition(h, natal, self.conds) for h in range(1, 13)}
        self.kchart = kp.build(jd, float(b["latitude"]), float(b["longitude"]))
        self.yogas = find_yogas(natal)
        order = sorted(SEVEN, key=lambda p: -self.P[p]["degree_in_sign"])
        self.karaka = dict(zip(["AK", "AmK", "BK", "MK", "PK", "GK", "DK"], order))
        self.birth_date = datetime.fromisoformat(b["local_iso"]).date()
        self.evidence: list[str] = []

    def sign_of(self, h: int) -> int:
        return (self.lagna + h - 1) % 12

    def lord(self, h: int) -> str:
        return SIGN_LORDS[self.sign_of(h)]

    def occupants(self, h: int) -> list[str]:
        return [p for p in PLANETS if self.signs[p] == self.sign_of(h)]

    def aspecting(self, h: int) -> list[str]:
        return [p for p in aspects_on_sign(self.signs, self.sign_of(h)) if p not in self.occupants(h)]

    def strength(self, p: str) -> float:
        return max(-2.0, min(2.0, self.conds[p]["score"]))

    def hscore(self, h: int) -> float:
        return self.houses[h]["score"]

    def linked(self, a: str, b: str) -> str | None:
        """Classical connection between two planets: conjunction, mutual aspect or sign exchange."""
        sa, sb = self.signs[a], self.signs[b]
        if sa == sb:
            return "together in one sign"
        if SIGN_LORDS[sa] == b and SIGN_LORDS[sb] == a:
            return "exchanging signs"
        a_sees = any((sa + d - 1) % 12 == sb for d in GRAHA_DRISHTI[a])
        b_sees = any((sb + d - 1) % 12 == sa for d in GRAHA_DRISHTI[b])
        if a_sees and b_sees:
            return "aspecting each other"
        return None

    def age_on(self, iso: str) -> int:
        d = datetime.fromisoformat(iso[:10]).date()
        return d.year - self.birth_date.year - ((d.month, d.day) < (self.birth_date.month, self.birth_date.day))

    def kp_signifies(self, planet: str) -> list[int]:
        return sorted(self.kchart["significations"][planet])

    def judge(self, topic_key: str) -> dict:
        t = TOPICS[topic_key]
        return kp.judge_cusp(self.kchart, t.kp_cusp, set(t.yes), set(t.deny))

    def windows(self, topic_key: str, months: int, top: int, min_age: int = 17) -> list[dict]:
        """The best Pratyantardashas (sub-sub-periods, weeks to months long) for a matter: KP significations of the
        three period lords plus Jupiter and Saturn activating the matter's house or its lord. At most one window per
        Antardasha, so the list spreads across the years instead of repeating one long period."""
        t = TOPICS[topic_key]
        end = self.now + timedelta(days=30.44 * months)
        main_sign = self.sign_of(t.houses[0])
        lord_sign = self.signs[self.lord(t.houses[0])]
        sig = self.kchart["significations"]

        def touch(ps: int, planet: str) -> bool:
            return ps in (main_sign, lord_sign) or any((ps + h - 1) % 12 in (main_sign, lord_sign)
                                                       for h in GRAHA_DRISHTI[planet])

        best: dict[tuple, dict] = {}
        for md, ad, pd, a0, b in iter_pratyantars(self.n, self.now, end):
            a = max(a0, self.now)
            if (b - a).days < 14:
                continue
            g = 0.25 * _grade_houses(sig[md], t)[0] + 0.4 * _grade_houses(sig[ad], t)[0] + 0.35 * _grade_houses(sig[pd], t)[0]
            jd = eph.jd_from_datetime(a + (b - a) / 2)
            js = int(eph.position(jd, JUPITER, self.ay)[0] // 30)
            ss = int(eph.position(jd, SATURN, self.ay)[0] // 30)
            score = g + (0.5 if touch(js, JUPITER) else 0) + (0.3 if touch(ss, SATURN) else 0)
            row = {"start": a.date().isoformat(), "end": b.date().isoformat(), "score": round(score, 2),
                   "double_transit": touch(js, JUPITER) and touch(ss, SATURN), "lords": f"{md}–{ad}–{pd}",
                   "open_now": a0 <= self.now}
            key = (md, ad)
            if key not in best or score > best[key]["score"]:
                best[key] = row
        rows = sorted((r for r in best.values() if self.age_on(r["start"]) >= min_age), key=lambda r: -r["score"])
        picked = [r for r in rows if r["score"] >= 1.2][:top]
        if len(picked) < 2:  # a quiet stretch: still name the best openings, marked honestly as moderate or modest
            picked += [r for r in rows if -0.5 < r["score"] < 1.2][: 2 - len(picked)]
        for r in picked:
            r["strength"] = "very strong" if r["score"] >= 2.3 else "strong" if r["score"] >= 1.7 else \
                "good" if r["score"] >= 1.2 else "moderate" if r["score"] > 0.3 else "modest"
            r["age"] = self.age_on(r["start"])
        return sorted(picked, key=lambda r: r["start"])

    def ad_timeline(self, topic_key: str, years: int = 12, houses: tuple[int, ...] | None = None) -> list[dict]:
        """Antardasha-level timeline rated for one topic: the big chapters of the next `years` years."""
        t = TOPICS[topic_key]
        end = self.now + timedelta(days=365.25 * years)
        want = houses or t.houses[:2]
        rows = []
        for md in self.n["dashas"]["mahadashas"]:
            for ad in md.get("sub", []):
                a, b = datetime.fromisoformat(ad["start"]), datetime.fromisoformat(ad["end"])
                if b <= self.now or a >= end:
                    continue
                g_md = _grade_houses(self.kchart["significations"][md["lord"]], t)[0]
                g_ad, fav, deny = _grade_houses(self.kchart["significations"][ad["lord"]], t)
                owned = {h for h in range(1, 13) if self.lord(h) == ad["lord"]} | {self.P[ad["lord"]]["house"]}
                bonus = 0.3 if owned & set(want) else 0.0
                bonus -= 0.2 if owned & {8, 12} and not owned & set(want) else 0.0
                score = round(0.4 * g_md + 0.6 * g_ad + bonus + 0.1 * self.strength(ad["lord"]), 2)
                ad_sig = sorted(self.kchart["significations"][ad["lord"]])
                other = [h for h in ad_sig if h in t.deny] + [h for h in ad_sig if h not in t.yes and h not in t.deny]
                rows.append({"start": max(a, self.now).date().isoformat(), "end": b.date().isoformat(),
                             "md": md["lord"], "ad": ad["lord"], "score": score, "fav": fav, "deny": deny,
                             "other": other})
        ranked = sorted(r["score"] for r in rows)
        for r in rows:
            pct = ranked.index(r["score"]) / max(len(ranked) - 1, 1)
            r["rating"] = rating(r["score"], pct)
        return rows

    def transits(self, planet: str, years: float = 5.0) -> list[tuple[int, str, str]]:
        """(sign, start, end) segments of a slow planet's sidereal transit over the next years (daily steps)."""
        out: list[list] = []
        t = self.now
        stop = self.now + timedelta(days=365.25 * years)
        while t < stop:
            s = int(eph.position(eph.jd_from_datetime(t), planet, self.ay)[0] // 30)
            if out and out[-1][0] == s:
                out[-1][2] = t
            else:
                out.append([s, t, t])
            t += timedelta(days=1)
        merged: list[list] = []
        for seg in out:  # a retrograde dip back into the previous sign is folded into one stay
            if len(merged) >= 2 and merged[-2][0] == seg[0] and (merged[-1][2] - merged[-1][1]).days < 200:
                dip = merged.pop()
                merged[-1][2] = seg[2]
                merged[-1].append(SIGNS[dip[0]])
            else:
                merged.append(list(seg))
        return [(m[0], m[1].date().isoformat(), m[2].date().isoformat()) for m in merged]


def rating(score: float, pct: float = 0.5) -> str:
    """A chapter's rating: its rank among the person's own coming chapters (pct 0..1), held to absolute limits so a
    weak period is never called a peak and a strong one never called slow."""
    if score <= -1.0:
        return "testing"
    if pct >= 0.75 and score >= 0.6:
        return "peak"
    if pct >= 0.4 and score >= 0.1:
        return "good"
    if pct < 0.15 or score < -0.3:
        return "slow"
    return "steady"


RATING_TEXT = {"peak": "Peak period", "good": "Good period", "steady": "Steady period", "slow": "Slow period",
               "testing": "Testing period"}


def _merge_timeline(rows: list[dict]) -> list[dict]:
    """Join neighbouring antardashas with the same rating inside one mahadasha, so the timeline reads in chapters.
    """
    out: list[dict] = []
    for r in rows:
        if out and out[-1]["md"] == r["md"] and out[-1]["rating"] == r["rating"] and out[-1]["end"] >= r["start"][:10]:
            m = out[-1]
            m["end"] = r["end"]
            m["lords"].append(r["ad"])
            m["score"] = max(m["score"], r["score"])
            m["fav"] = list(dict.fromkeys(m["fav"] + r["fav"]))
            m["other"] = list(dict.fromkeys(m["other"] + r["other"]))
        else:
            out.append({**r, "lords": [r["ad"]]})
    return out


def _band_word(score: float, strong: str, good: str, fair: str, weak: str) -> str:
    return strong if score >= 1.0 else good if score >= 0.35 else fair if score > -0.35 else weak


WHAT = {"growth": "a new job, raise or promotion", "change": "changing jobs", "business": "starting or growing a business",
        "earning": "income growth", "property": "buying property or a vehicle", "investment": "investing",
        "marriage": "commitment or marriage", "romance": "romance and new love"}
LABEL = {"growth": "New job, raise or promotion", "change": "Changing jobs", "business": "Starting or growing a business",
         "earning": "Income growth", "property": "Property or vehicle", "investment": "Investing",
         "marriage": "Commitment or marriage", "romance": "Romance"}


def _strength_parts(items: list[dict]) -> list[str]:
    """['very strong for changing jobs', 'strong for a business and investing']: matters grouped by strength."""
    by: dict[str, list[str]] = {}
    for i in items:
        by.setdefault(i["strength"], []).append(WHAT[i["kind"]])
    return [f"{st} for {and_join(whats)}" for st, whats in by.items()]


def _merge_windows(groups: list[tuple[str, list[dict]]]) -> list[dict]:
    """One row per date range: several matters often peak in the same sub-period, so they are listed together
    instead of repeating the same dates."""
    rows: dict[tuple[str, str], dict] = {}
    for kind, ws in groups:
        for w in ws:
            r = rows.setdefault((w["start"], w["end"]), {
                "start": w["start"], "end": w["end"], "age": w["age"], "lords": w["lords"], "open_now": w["open_now"],
                "score": w["score"], "double_transit": False, "items": []})
            r["items"].append({"kind": kind, "label": LABEL[kind], "strength": w["strength"],
                               "double_transit": w["double_transit"]})
            r["score"] = max(r["score"], w["score"])
            r["double_transit"] = r["double_transit"] or w["double_transit"]
    out = sorted(rows.values(), key=lambda r: r["start"])
    for r in out:
        r["items"].sort(key=lambda i: -STRENGTH_RANK[i["strength"]])
        top = r["items"][0]
        r.update(kind=top["kind"], label=top["label"], strength=top["strength"])
        parts = _strength_parts(r["items"])
        dt = (" Jupiter and Saturn both support it in the sky, which makes it more reliable."
              if r["double_transit"] else "")
        quiet = " It is the best opening in a quieter stretch." if top["strength"] in ("moderate", "modest") else ""
        r["why"] = (f"Your planetary periods ({r['lords']}) switch "
                    f"{'this matter' if len(r['items']) == 1 else 'these matters'} on.{dt}{quiet}")
        r["text"] = f"{cap(and_join(parts))}. {r['why']}"
    return out


def _next_any(ws: list[dict], what: str, skip_open: bool = False) -> str | None:
    """'Next career window: dates (age): very strong for X and good for Y. Strongest: ...' from the merged windows.
    skip_open leaves out a window that is already running (the 'right now' line names it)."""
    if skip_open:
        ws = [w for w in ws if not w.get("open_now")]
    if not ws:
        return None
    first = ws[0]
    best = max(ws, key=lambda w: (STRENGTH_RANK[w["strength"]], -ws.index(w)))
    line = f"Next {what} window: {span(first)} (age {first['age']}): " + and_join(_strength_parts(first["items"])) + "."
    if best is not first and STRENGTH_RANK[best["strength"]] > STRENGTH_RANK[first["strength"]]:
        line += f" Strongest: {span(best)}, {best['strength']} for {WHAT[best['kind']]}."
    return line


def _now_line(tl: list[dict], what: str, ws: list[dict] | None = None) -> str | None:
    """'Right now, until Jan 2027: a slow period for career growth. From Jan 2027: a steady period.'

    A window that is already open is named here as well, so a slow chapter and a strong window running inside it read
    as one picture instead of a contradiction."""
    if not tl:
        return None
    r = tl[0]
    w = ws[0] if ws and ws[0].get("open_now") else None
    if w:
        hard = r["rating"] in ("slow", "testing")
        line = (f"Right now, until {month(r['end'])}: a {r['rating']} period{' overall' if hard else ''} for {what}, "
                f"{'but' if hard else 'and'} a shorter window that is {and_join(_strength_parts(w['items']))} is open "
                f"now, until {month(w['end'])}.")
    else:
        line = f"Right now, until {month(r['end'])}: a {r['rating']} period for {what}."
    if len(tl) > 1:
        line += f" From {month(tl[1]['start'])}: a {tl[1]['rating']} period."
    return line


def _next_line(ws: list[dict], kind: str, skip_open: bool = False) -> str | None:
    """'Next window for X: dates (strength). Strongest: dates.' from the merged windows."""
    mine = [w for w in ws if any(i["kind"] == kind for i in w["items"]) and not (skip_open and w.get("open_now"))]
    if not mine:
        return None
    strength = {id(w): next(i["strength"] for i in w["items"] if i["kind"] == kind) for w in mine}
    first = mine[0]
    best = max(mine, key=lambda w: (STRENGTH_RANK[strength[id(w)]], -mine.index(w)))
    line = f"Next window for {WHAT[kind]}: {span(first)} ({strength[id(first)]})."
    if best is not first and STRENGTH_RANK[strength[id(best)]] > STRENGTH_RANK[strength[id(first)]]:
        line += f" Strongest: {span(best)} ({strength[id(best)]})."
    return line


def _yogas_for(c: Ctx, topics: set[str]) -> list[dict]:
    return [y for y in c.yogas if topics & set(y.get("topics", []))]


def dig_text(c: Ctx, p: str) -> str:
    """'in its own sign', or 'in its weakest sign, but the weakness is cancelled' (neecha bhanga)."""
    d = c.conds[p]["dignity"]
    nb = ", but the weakness is cancelled" if d == "debilitated" and c.P[p].get("neechabhanga") else ""
    return DIGNITY_PLAIN.get(d, d) + nb


def _house_plain(c: Ctx, h: int, title: str) -> str:
    """A house's strength in plain words: its ruler, who sits there, Jupiter's protection and Ashtakavarga support."""
    hc = c.houses[h]
    lord = hc["lord"]
    lc = c.conds[lord]
    bits = [f"its ruler {pname(lord)} is {band(lc['score'])} ({dig_text(c, lord)})"]
    for o in hc["occupants"]:
        helps = o in NATURAL_BENEFICS or h in UPACHAYA
        bits.append(f"{pname(o)} sits in it ({'helps' if helps else 'adds pressure'})")
    if JUPITER in hc["aspected_by"] and JUPITER not in hc["occupants"]:
        bits.append("Jupiter's aspect protects it")
    sav = hc["sav"]
    bits.append(f"it has {sav} Ashtakavarga points ({'above' if sav >= 30 else 'below' if sav < 25 else 'close to'} "
                "the average of 28)")
    return f"{title}: {hc['band']}. {cap(and_join(bits))}."


# ============================================================================== career

def _career_significators(c: Ctx) -> tuple[dict[str, float], dict[str, list[str]]]:
    w: dict[str, float] = defaultdict(float)
    why: dict[str, list[str]] = defaultdict(list)

    def add(p: str, pts: float, reason: str) -> None:
        w[p] += pts
        if reason not in why[p]:
            why[p].append(reason)

    l10 = c.lord(10)
    add(l10, 3.0, "rules your 10th house of career")
    for p in c.occupants(10):
        add(p, 2.5, "sits in your 10th house of career")
    for p in c.aspecting(10):
        add(p, 1.0, "aspects your 10th house")
    add(SIGN_LORDS[c.signs[l10]], 0.8, f"hosts your career lord {l10}")
    add(c.P[l10]["nakshatra"]["lord"], 1.0, f"is the star lord of your career lord {l10} (it delivers its results)")
    add(c.karaka["AmK"], 2.0, "is your Amatyakaraka, the planet of profession in Jaimini astrology")
    # Varahamihira (Brihat Jataka 10.1): the lord of the Navamsa held by the 10th lord from the strongest of
    # Lagna, Moon and Sun shows the source of livelihood
    refs = [("Lagna", c.lagna, c.lord(1)), ("Moon", c.moon, MOON), ("Sun", c.signs[SUN], SUN)]
    strongest = max(refs, key=lambda r: c.strength(r[2]))
    for name, sign, _ in refs:
        lord10 = SIGN_LORDS[(sign + 9) % 12]
        nav = SIGN_LORDS[c.P[lord10]["d9_sign_index"]]
        add(nav, 2.2 if name == strongest[0] else 0.8,
            f"is the Navamsa lord of the 10th lord from your {name} (Varahamihira's rule for the source of livelihood)")
    d10_lagna = c.n["lagna"].get("d10_sign_index")
    if d10_lagna is not None:
        add(SIGN_LORDS[d10_lagna], 1.2, "rules the ascendant of your Dasamsa (D10, the career chart)")
        add(SIGN_LORDS[(d10_lagna + 9) % 12], 1.8, "rules the 10th house of your Dasamsa (D10)")
    for p in PLANETS:
        if c.P[p].get("d10_house") in (1, 10):
            add(p, 1.0, f"sits in the {nth(c.P[p]['d10_house'])} house of your Dasamsa (D10)")
    csl = c.kchart["cusps"][9]["sub_lord"]
    add(csl, 2.0, "is the sub lord of your 10th cusp, which decides career in KP")
    add(c.kchart["planets"][csl]["star_lord"], 1.0, f"is the star lord of your KP career sub lord {csl}")
    for p in list(w):
        w[p] *= 1 + 0.12 * c.strength(p)
    return dict(w), dict(why)


def _rank_professions(c: Ctx, w: dict[str, float], why: dict[str, list[str]]) -> list[dict]:
    elements = {ELEMENT[c.sign_of(10)]}
    d10_lagna = c.n["lagna"].get("d10_sign_index")
    if d10_lagna is not None:
        elements.add(ELEMENT[(d10_lagna + 9) % 12])
    rows = []
    for name, coef, els, examples in PROFESSIONS:
        contrib = sorted(((w.get(p, 0) * k, p) for p, k in coef.items()), reverse=True)
        score = sum(v for v, _ in contrib) + (0.6 if elements & set(els) else 0)
        top = [p for v, p in contrib if v > 0.8][:2]
        rows.append({"name": name, "score": score, "examples": examples, "planets": top})
    rows.sort(key=lambda r: -r["score"])
    best = rows[0]["score"] or 1
    out = []
    for r in rows[:6]:
        pct = round(100 * r["score"] / best)
        reasons = [cap(f"{pname(p)} {why[p][0]}") for p in r["planets"] if why.get(p)]
        out.append({"name": r["name"], "fit": "Excellent fit" if pct >= 90 else "Strong fit" if pct >= 75 else "Good fit",
                    "pct": pct, "examples": r["examples"], "why": reasons})
    return out


def _work_type(c: Ctx) -> dict:
    sig = c.kchart["significations"]
    csl = c.kchart["cusps"][9]["sub_lord"]
    star = c.kchart["planets"][csl]["star_lord"]
    houses = set(sig[csl]) | set(sig[star])
    s = {"job": 0.0, "business": 0.0, "government": 0.0, "foreign": 0.0}
    why: dict[str, list[str]] = defaultdict(list)
    if 6 in houses:
        s["job"] += 1.5
        why["job"].append("your KP career sub lord points to the 6th house of service")
    if 7 in houses:
        s["business"] += 1.5
        why["business"].append("your KP career sub lord points to the 7th house of trade and partners")
    s["job"] += 0.4 * c.hscore(6)
    s["business"] += 0.4 * c.hscore(7) + 0.3 * c.hscore(3) + 0.2 * c.strength(MERCURY)
    l10, l7, l6 = c.lord(10), c.lord(7), c.lord(6)
    if c.P[l10]["house"] == 7 or c.P[l7]["house"] == 10 or c.linked(l10, l7):
        s["business"] += 1.0
        why["business"].append("your career lord and partnership lord are connected")
    if c.P[l10]["house"] == 6 or c.P[l6]["house"] == 10 or c.linked(l10, l6):
        s["job"] += 1.0
        why["job"].append("your career lord and service lord are connected")
    sun_link = SUN in c.occupants(10) or SUN in c.aspecting(10) or l10 == SUN or c.linked(SUN, l10)
    if sun_link:
        s["government"] += 1.2 + 0.3 * c.strength(SUN)
        why["government"].append("the Sun, the planet of government, is linked to your career house")
    if SATURN in c.occupants(10) or l10 == SATURN or c.linked(SATURN, l10):
        s["government"] += 0.5
        s["job"] += 0.4
        why["government"].append("Saturn, the planet of large institutions, is linked to your career")
    if SUN in (csl, star):
        s["government"] += 0.8
        why["government"].append("the Sun is part of your KP career sub lord chain")
    if 12 in houses or RAHU in c.occupants(10) or c.P[l10]["house"] in (9, 12) or c.linked(c.lord(12), l10):
        s["foreign"] += 1.2
        why["foreign"].append("your career significators touch the 12th house of foreign lands or Rahu")
    if RAHU in c.occupants(10) or RAHU in c.aspecting(10):
        s["foreign"] += 0.5
    label = {"job": "A salaried job (private sector)", "business": "Your own business or a partnership",
             "government": "Government or public sector", "foreign": "Multinational or foreign work"}
    ranked = sorted(s, key=lambda k: -s[k])
    return {"ranked": [{"key": k, "label": label[k], "score": round(s[k], 2), "why": why.get(k, [])} for k in ranked],
            "best": label[ranked[0]], "second": label[ranked[1]]}


def career(c: Ctx) -> dict:
    w, why = _career_significators(c)
    fields = _rank_professions(c, w, why)
    kind = _work_type(c)
    promise = 0.45 * c.hscore(10) + 0.2 * c.hscore(11) + 0.15 * c.hscore(6) + 0.2 * (c.judge("job")["score"] / 2)
    yog = _yogas_for(c, {"career", "business"})
    promise += 0.15 * len([y for y in yog if y["quality"] == "supportive"]) - 0.1 * len([y for y in yog if y["quality"] != "supportive"])
    growth = c.windows("promotion", 60, 5)
    change = c.windows("job_change", 60, 3)
    business = c.windows("business", 60, 3)
    windows = _merge_windows([("growth", growth), ("change", change), ("business", business)])
    timeline = _merge_timeline(c.ad_timeline("promotion", 12))
    top = sorted(w, key=lambda p: -w[p])[:3]
    l10 = c.lord(10)
    peak = max(timeline, key=lambda r: r["score"]) if timeline else None
    summary = [
        f"Your strongest career planets are {and_join([PLANET_WORD[p] for p in top])}. Together they point first to "
        f"{low(fields[0]['name'])}, then {low(fields[1]['name'])}.",
        f"Best working set-up: {low(kind['best'])}, then {low(kind['second'])}.",
        "Career promise: " + _band_word(promise, "strong: you can rise high in your field.",
                                        "good: steady rise with consistent effort.",
                                        "ordinary: success comes through skill-building and the right timing.",
                                        "needs patience: build skills now; your good periods matter more than most."),
        _now_line(timeline, "career growth", windows),
        _next_any(windows, "career", skip_open=True) or (None if windows else (
            "No clear career window in the next five years by your periods: a time to build skills and reputation for "
            "the chapters below.")),
    ]
    if peak:
        word = "Biggest" if peak["rating"] in ("peak", "good") else "Best"
        summary.append(f"{word} career chapter in the next 12 years: {month(peak['start'])} to {month(peak['end'])} "
                       f"({peak['md']}–{'/'.join(peak['lords'])} periods).")
    sections = [
        {"title": "Why these careers", "items": [f"{cap(PLANET_WORD[p])}: {'; '.join(why[p][:3])}." for p in top]},
        {"title": "Strength of your career houses", "items": [
            _house_plain(c, 10, "10th house (career)"),
            _house_plain(c, 11, "11th house (gains and promotions)"),
            _house_plain(c, 6, "6th house (service, competition, daily work)"),
            _house_plain(c, 3, "3rd house (initiative and skills)"),
            f"Your career lord {pname(l10)} is {dig_text(c, l10)}, in your {nth(c.P[l10]['house'])} house: work "
            f"connects with {HOUSE_WORD[c.P[l10]['house']]}.",
        ]},
        {"title": "Career yogas in your chart", "items": [f"{y['name']}: {y['effect']}." for y in yog]
         or ["No major career yoga, so the timing of your periods matters most."]},
        {"title": "Your working style", "items": _working_style(c)},
    ]
    ev = [f"10th lord {l10}; occupants {', '.join(c.occupants(10)) or 'none'}; aspects {', '.join(c.aspecting(10)) or 'none'}",
          f"KP 10th cusp sub lord {c.kchart['cusps'][9]['sub_lord']} signifies {c.kp_signifies(c.kchart['cusps'][9]['sub_lord'])}",
          f"Amatyakaraka {c.karaka['AmK']}; Atmakaraka {c.karaka['AK']}",
          "Significator weights: " + ", ".join(f"{p} {w[p]:.1f}" for p in sorted(w, key=lambda p: -w[p])[:6])]
    return {"area": "career", "headline": f"Built for {low(fields[0]['name'])}",
            "summary": [x for x in summary if x], "ranked": fields, "ranked_title": "Careers that fit you best",
            "type": {"title": "Job, business or government?", "items": kind["ranked"]},
            "windows": windows, "timeline": [_tl(r, "career") for r in timeline], "sections": sections,
            "evidence": ev, "promise": round(promise, 2)}


def _working_style(c: Ctx) -> list[str]:
    out = []
    for p, good, fair in (
            (SUN, "natural authority: you do best when trusted to lead", "authority grows with experience; seek mentors early"),
            (SATURN, "outstanding staying power and discipline", "consistency is your secret weapon; slow builds win"),
            (MERCURY, "sharp with analysis, numbers and communication", "skills sharpen with practice and learning"),
            (MARS, "drive and courage to take on hard problems", "channel energy into one goal at a time"),
            (JUPITER, "good judgement; people trust your advice", "find a mentor; your judgement matures with age")):
        level = "strong" if c.strength(p) >= 0.6 else "average" if c.strength(p) > -0.6 else "weak"
        out.append(f"{cap(pname(p))} is {level} in your chart: {good if level == 'strong' else fair}.")
    return out


def _tl(r: dict, area: str) -> dict:
    return {"start": r["start"], "end": r["end"], "lords": f"{r['md']}–{'/'.join(r['lords'])}", "rating": r["rating"],
            "label": RATING_TEXT[r["rating"]], "text": _tl_text(r, area)}


TL_AREA = {"career": ("career growth", "keep building skills and avoid risky moves"),
           "money": ("income and savings", "control spending and avoid big financial risks"),
           "love": ("love, commitment and family life", "be patient and nurture what you have")}


def _tl_text(r: dict, area: str) -> str:
    good, careful = TL_AREA[area]
    fav = houses_text(r["fav"][:3])
    instead = " or for ".join(INSTEAD[h] for h in r["other"][:2])
    if r["rating"] in ("peak", "good"):
        return (f"{'A high point' if r['rating'] == 'peak' else 'Supportive'} for {good}: the period's planets activate "
                f"{fav or 'the houses that matter here'}.")
    if r["rating"] == "steady":
        return f"Ordinary for {good}: progress comes through steady effort." + (
            f" It is also good for {instead}." if instead else "")
    return f"Slower for {good}; {careful}." + (f" This chapter is better used for {instead}." if instead else "")


# ============================================================================== money

EXPENSE_BY_HOUSE = {
    1: "on yourself: health, looks and personal growth", 2: "on family needs, food and keeping up appearances",
    3: "on travel, gadgets, hobbies and siblings", 4: "on your home, vehicles, property and comforts",
    5: "on children, education, entertainment and speculation", 6: "on health, loans, legal matters or competition",
    7: "on your partner, business partners and travel", 8: "on sudden repairs, taxes, insurance and debts",
    9: "on travel, religion, charity, higher studies or your father", 10: "on career growth, status and your work set-up",
    11: "on friends, social life and elder siblings", 12: "on travel abroad, comforts, charity and hospital bills",
}
ASSETS = {
    SUN: "gold, government bonds and shares of large, established companies",
    MOON: "fixed and recurring deposits, silver, and everyday-consumer businesses",
    MARS: "land, real estate and engineering or infrastructure companies",
    MERCURY: "diversified mutual funds, technology or trading businesses, and only light short-term trading",
    JUPITER: "gold, banking and finance shares, debt funds and long-term index funds",
    VENUS: "consumer, luxury and hospitality businesses, jewellery and art",
    SATURN: "long-term index funds, property held for many years, and industrial or energy companies",
    RAHU: "technology and international funds, in limited amounts",
    KETU: "gold and carefully researched, contrarian picks",
}


def _investment_style(c: Ctx) -> list[str]:
    """Asset types the chart leans to: the planets ruling and occupying the investment and gains houses."""
    w: dict[str, float] = defaultdict(float)
    role: dict[str, str] = {}

    def add(p: str, pts: float, why: str) -> None:
        w[p] += pts
        role.setdefault(p, why)

    add(c.lord(5), 2.0, "your 5th lord of investments")
    add(c.kchart["cusps"][4]["sub_lord"], 1.5, "the KP sub lord of your 5th cusp")
    add(c.lord(11), 1.5, "your 11th lord of gains")
    add(c.lord(2), 1.5, "your 2nd lord of savings")
    for p in c.occupants(5):
        add(p, 1.0, "a planet in your 5th house")
    add(JUPITER, 1.0, "the natural significator of wealth")
    ranked = sorted(w, key=lambda p: -w[p] * (1 + 0.15 * c.strength(p)))[:2]
    out = [f"{cap(ASSETS[p])} ({pname(p)}, {role[p]})." for p in ranked]
    return out + ["These are astrological leanings, not financial advice; judge every investment on its own merits."]


def money(c: Ctx) -> dict:
    yog = _yogas_for(c, {"money", "business"})
    wealth_yogas = [y for y in yog if y["quality"] == "supportive"]
    promise = (0.3 * c.hscore(2) + 0.3 * c.hscore(11) + 0.15 * c.hscore(9) + 0.1 * c.hscore(5) + 0.15 * c.hscore(1)
               + 0.15 * len(wealth_yogas) + 0.2 * (c.judge("money")["score"] / 2))
    # where income comes from
    src: dict[int, float] = defaultdict(float)
    src_why: dict[int, list[str]] = defaultdict(list)
    l11, l2, l12 = c.lord(11), c.lord(2), c.lord(12)
    src[c.P[l11]["house"]] += 3
    src_why[c.P[l11]["house"]].append(f"your gains lord {pname(l11)} sits in this house")
    src[c.P[l2]["house"]] += 2
    src_why[c.P[l2]["house"]].append(f"your wealth lord {pname(l2)} sits in this house")
    csl11 = c.kchart["cusps"][10]["sub_lord"]
    for h in c.kp_signifies(csl11):
        if h not in (8, 12):
            src[h] += 0.6
            src_why[h].append("your KP gains sub lord points here")
    src[10] += 0.8  # career income is the default channel for most people
    ranked_src = sorted(src, key=lambda h: -src[h])[:4]
    channels = []
    for i, h in enumerate(ranked_src):
        fit = "Main source" if i == 0 else "Strong source" if src[h] >= 2 else "Supporting source"
        channels.append({"name": cap(INCOME_BY_HOUSE[h]), "fit": fit,
                         "why": [cap(x) for x in src_why.get(h, [])[:2]] or ["Your career is the usual channel for most charts"]})
    for p in c.occupants(2) + c.occupants(11):
        channels.append({"name": cap(INCOME_BY_PLANET[p]), "fit": "Flavour",
                         "why": [f"{cap(pname(p))} sits in your {nth(c.P[p]['house'])} house of {HOUSE_WORD[c.P[p]['house']]}"]})
    # when wealth matures: the stronger of the 2nd and 11th lords
    mat_lord = max((l2, l11), key=lambda p: c.strength(p))
    mat_age = MATURITY[mat_lord]
    age_now = c.age_on(c.now.date().isoformat())
    spec = c.judge("investment")
    prop = c.judge("property")
    earn = c.windows("money", 60, 5)
    prop_w = c.windows("property", 72, 3)
    inv_w = c.windows("investment", 36, 3)
    windows = _merge_windows([("earning", earn), ("property", prop_w), ("investment", inv_w)])
    timeline = _merge_timeline(c.ad_timeline("money", 12, houses=(2, 11)))
    gochara = _money_gochara(c)
    spend_house = c.P[l12]["house"]
    summary = [
        "Wealth promise: " + _band_word(promise, "strong: you can build real, lasting wealth.",
                                        "good: steady growth, especially through your main channels below.",
                                        "ordinary: wealth comes from discipline and good timing more than luck.",
                                        "needs care: keep expenses tight and grow savings patiently."),
        f"Your main income channel: {low(channels[0]['name'])}; next, {low(channels[1]['name'])}.",
        (f"Money tends to settle from age {mat_age}, when {pname(mat_lord)}, the stronger of your wealth lords, matures "
         "in classical astrology" + (", so you are already in that phase." if age_now >= mat_age else ".")),
        _now_line(timeline, "income and savings", windows),
        _next_any(windows, "money", skip_open=True) or (None if windows else (
            "No standout money window in the next five years by your periods: grow income steadily and save through "
            "the chapters below.")),
        "Stocks and speculation: " + ("suit you in moderation; your 5th cusp leans to gains." if spec["score"] >= 0.5
                                      else "only small, careful bets; steady investments suit you better." if spec["score"] > -0.5
                                      else "avoid speculation; your chart favours steady assets."),
        "Property: " + ("well promised." if prop["score"] >= 0.5 else "possible with planning." if prop["score"] > -0.5
                        else "comes later or needs extra care.")
        + (" " + _next_line(windows, "property") if _next_line(windows, "property") else ""),
        f"Where money tends to go: {EXPENSE_BY_HOUSE[spend_house]}.",
    ]
    spend = [f"Your 12th lord (the house of expenses) {pname(l12)} sits in your {nth(spend_house)} house, so money "
             f"tends to go {EXPENSE_BY_HOUSE[spend_house]}."]
    for p in c.occupants(12):
        spend.append(f"{cap(pname(p))} sits in your 12th house: " + {
            RAHU: "foreign, online or unusual expenses; set limits.", SATURN: "slow, steady outflows; plan big costs early.",
            MARS: "quick, impulsive spending; pause before big purchases.", JUPITER: "generous giving; spending on growth and charity.",
            VENUS: "comfort, beauty and travel; also gains from foreign links.", MOON: "spending follows mood; budget monthly.",
            MERCURY: "many small expenses; track them.", SUN: "spending on status or for your father; government dues.",
            KETU: "losses through neglect; review subscriptions and insurance."}[p])
    spend.append("Keep savings safe: " + ("your 2nd house is well protected." if c.hscore(2) >= 0.35 else
                                          "build an emergency fund first; your 2nd house needs support."))
    sections = [
        {"title": "Strength of your money houses", "items": [
            _house_plain(c, 2, "2nd house (savings and family wealth)"),
            _house_plain(c, 11, "11th house (income and gains)"),
            _house_plain(c, 9, "9th house (fortune)"),
            _house_plain(c, 5, "5th house (investments)"),
            _house_plain(c, 12, "12th house (expenses)"),
        ]},
        {"title": "Where your money goes", "items": spend},
        {"title": "Investments that suit you", "items": _investment_style(c)},
        {"title": "Wealth yogas in your chart", "items": [f"{y['name']}: {y['effect']}." for y in yog]
         or ["No classical wealth yoga stands out, so steady saving and your good periods do the work."]},
        {"title": "Jupiter and Saturn over the next five years", "items": gochara},
    ]
    ev = [f"2nd lord {l2} ({c.conds[l2]['dignity']}, house {c.P[l2]['house']}); 11th lord {l11} ({c.conds[l11]['dignity']}, house {c.P[l11]['house']}); 12th lord {l12} in house {spend_house}",
          f"KP 2nd cusp sub lord {c.kchart['cusps'][1]['sub_lord']} grade {c.judge('money')['score']}; 5th cusp grade {spec['score']}; 4th cusp grade {prop['score']}",
          f"KP 11th cusp sub lord {csl11} signifies {c.kp_signifies(csl11)}"]
    return {"area": "money", "headline": f"Money flows through {low(channels[0]['name'])}",
            "summary": [x for x in summary if x], "ranked": channels[:5], "ranked_title": "Where your money comes from",
            "type": None, "windows": windows, "timeline": [_tl(r, "money") for r in timeline], "sections": sections,
            "evidence": ev, "promise": round(promise, 2)}


def _money_gochara(c: Ctx) -> list[str]:
    out = []
    for s, a, b in c.transits(JUPITER, 5):
        hm = (s - c.moon) % 12 + 1
        hl = (s - c.lagna) % 12 + 1
        if hm in (2, 5, 7, 9, 11) or hl in (2, 11):
            what = "income and savings grow more easily" if 11 in (hm, hl) or 2 in (hm, hl) else "a supportive, lucky year"
            out.append(f"Jupiter in {SIGNS[s]} ({month(a)} to {month(b)}): {nth(hl)} from your Lagna, {nth(hm)} from your "
                       f"Moon: {what}.")
    for s, a, b in c.transits(SATURN, 5):
        hm = (s - c.moon) % 12 + 1
        if hm in (12, 1, 2):
            out.append(f"Saturn in {SIGNS[s]} ({month(a)} to {month(b)}): Sade Sati phase; spend carefully and avoid big "
                       "loans or risky bets.")
        elif hm == 8:
            out.append(f"Saturn in {SIGNS[s]} ({month(a)} to {month(b)}): 8th from your Moon; protect savings.")
        elif hm in (3, 6, 11):
            out.append(f"Saturn in {SIGNS[s]} ({month(a)} to {month(b)}): {nth(hm)} from your Moon, a classic period of "
                       "steady, hard-earned gains.")
    return out or ["No major Jupiter or Saturn money trigger in the next five years; your planetary periods decide."]


# ============================================================================== love

def _upapada(c: Ctx) -> int:
    s12 = c.sign_of(12)
    ls = c.signs[SIGN_LORDS[s12]]
    ul = (ls + (ls - s12) % 12) % 12
    if ul in (s12, (s12 + 6) % 12):  # Jaimini exception: the 10th from there
        ul = (ul + 9) % 12
    return ul


MANGAL_EXCEPT = {2: (2, 5), 4: (0, 7), 7: (3, 9), 8: (8, 11), 12: (1, 6)}  # house -> signs where Mars there is excused


def _mangal(c: Ctx) -> dict:
    mars = c.signs[MARS]
    hits = []
    for name, ref in (("Lagna", c.lagna), ("Moon", c.moon), ("Venus", c.signs[VENUS])):
        h = (mars - ref) % 12 + 1
        if h in (1, 2, 4, 7, 8, 12):
            hits.append((name, h))
    if not hits:
        return {"present": False, "text": "No Mangal dosha: Mars is not in a sensitive house from your Lagna, Moon or Venus."}
    cancel = []
    if mars in (0, 7, 9):
        cancel.append("Mars is in its own or exalted sign")
    if JUPITER in aspects_on_sign(c.signs, mars) or c.signs[JUPITER] == mars:
        cancel.append("Jupiter protects Mars by aspect or conjunction")
    if c.signs[MOON] == mars:
        cancel.append("Mars sits with the Moon")
    lagna_h = (mars - c.lagna) % 12 + 1
    if lagna_h in MANGAL_EXCEPT and mars in MANGAL_EXCEPT[lagna_h]:
        cancel.append(f"Mars in {SIGNS[mars]} in the {nth(lagna_h)} house is a classical exception")
    if c.lagna in (3, 4):
        cancel.append("Mars is a yogakaraka (a helpful planet) for your Lagna")
    where = ", ".join(f"{nth(h)} from your {n}" for n, h in hits)
    if cancel:
        return {"present": False, "cancelled": True, "text": f"Mars is {where}, the placement called Mangal dosha, but it is "
                f"cancelled: {'; '.join(cancel)}. No special matching is needed."}
    return {"present": True, "text": f"Mars is {where}, the placement called Mangal dosha. It mostly means strong passion "
            "and energy in relationships. Traditionally it is matched with a partner who has a similar placement; it is "
            "something to match, not to fear."}


def love(c: Ctx) -> dict:
    l7, l5 = c.lord(7), c.lord(5)
    j = c.judge("marriage")
    promise = 0.4 * (j["score"] / 2) + 0.3 * c.hscore(7) + 0.2 * c.strength(VENUS) / 2 + 0.1 * c.strength(JUPITER) / 2
    d9_lagna = c.n["lagna"]["d9_sign_index"]
    d9_7 = (d9_lagna + 6) % 12
    promise += 0.15 * (1 if c.P[SIGN_LORDS[d9_7]]["d9_sign_index"] in (d9_7, d9_lagna) else 0)
    delay = (SATURN in c.occupants(7) or c.signs[SATURN] in (c.signs[l7], c.signs[VENUS])
             or (SATURN in c.aspecting(7) and promise < 0.35))
    windows_m = c.windows("marriage", 96, 5, min_age=21)
    windows_r = c.windows("relationship", 36, 3, min_age=18)
    timeline = _merge_timeline(c.ad_timeline("marriage", 12, houses=(7, 2)))
    # love or arranged
    love_pts, arr_pts, lv_why, ar_why = 0.0, 0.0, [], []
    link = c.linked(l5, l7)
    if l5 == l7 or link or c.P[l5]["house"] == 7 or c.P[l7]["house"] == 5:
        love_pts += 2
        lv_why.append("your romance lord and marriage lord are connected")
    if c.linked(VENUS, MARS):
        love_pts += 1
        lv_why.append("Venus and Mars, the lovers' planets, are connected")
    if c.signs[RAHU] in (c.sign_of(5), c.sign_of(7)) or c.signs[RAHU] == c.signs[VENUS]:
        love_pts += 1
        lv_why.append("Rahu touches your love houses: an unconventional or self-chosen match")
    if 5 in c.kp_signifies(j["csl"]):
        love_pts += 1.5
        lv_why.append("your KP marriage sub lord points to the 5th house of romance")
    if 9 in c.kp_signifies(j["csl"]) or JUPITER in c.aspecting(7) or JUPITER in c.occupants(7):
        arr_pts += 1.2
        ar_why.append("Jupiter or the 9th house of tradition guides your marriage")
    if 2 in c.kp_signifies(j["csl"]):
        arr_pts += 0.6
        ar_why.append("your KP marriage sub lord points to the 2nd house of family")
    if c.hscore(9) > 0.5:
        arr_pts += 0.5
    style = ("A love marriage is more likely" if love_pts >= arr_pts + 1 else
             "An arranged or family-introduced match is more likely" if arr_pts >= love_pts + 1 else
             "Likely a mix: a match you choose that your family also welcomes")
    # partner profile
    s7 = SIGNS[c.sign_of(7)]
    dk = c.karaka["DK"]
    occ7 = c.occupants(7)
    looks = [LOOKS[p] for p in ([dk] + occ7)[:2]]
    nature = [PARTNER_BY_SIGN[s7]] + [NATURE[p] for p in ([dk] + occ7)[:2]]
    elem = ELEMENT[c.sign_of(7)]
    age = ("likely older or more mature than you" if SATURN in occ7 or c.linked(SATURN, l7) or dk == SATURN
           else "likely younger or youthful at heart" if MERCURY in occ7 or dk == MERCURY
           else "likely close to your age")
    far = c.P[l7]["house"] in (9, 12) or RAHU in occ7 or c.signs[l7] == c.sign_of(12)
    near = c.P[l7]["house"] in (2, 4)
    background = ("from a different city, culture or country" if far else
                  "from your own community or close to where you live" if near else "from a familiar but wider circle")
    spouse_w = _spouse_field(c)
    ul = _upapada(c)
    ul2 = (ul + 1) % 12
    ul2_occ = [p for p in PLANETS if c.signs[p] == ul2]
    ul2_txt = ("benefics in the 2nd from your Upapada support a lasting, comfortable marriage" if any(p in (JUPITER, VENUS, MERCURY, MOON) for p in ul2_occ)
               else "planets of effort in the 2nd from your Upapada: a marriage that grows stronger through shared work" if ul2_occ
               else "the 2nd from your Upapada is empty, so the marriage follows your periods and its lord")
    mangal = _mangal(c)
    meet = MEET_BY_HOUSE[c.P[l7]["house"]]
    windows = _merge_windows([("marriage", windows_m), ("romance", windows_r)])
    summary = [
        "Marriage promise: " + _band_word(promise, "clearly promised and well supported.", "promised; it comes at the right time.",
                                          "promised with effort and the right timing.", "comes with patience; your good periods matter most.")
        + (" Saturn's link to your 7th house suggests it settles a little later than average, but more lastingly." if delay else ""),
        _now_line(timeline, "love and commitment", windows),
        _next_line(windows, "marriage", skip_open=True) or (None if windows_m else (
            "No standout marriage window in the next eight years by your periods; the steady chapters below are the "
            "ones to use.")),
        f"{style}.",
        f"How you meet: {meet}.",
        f"Your partner: {nature[0]}" + (f", with a {nature[1]} side" if len(nature) > 1 else "") + f". Often {looks[0]}. "
        f"{cap(age)}, {background}.",
    ]
    partner = [
        {"name": "Nature", "text": cap("; ".join(dict.fromkeys(nature)))},
        {"name": "Look", "text": cap("; ".join(dict.fromkeys(looks)))},
        {"name": "Age", "text": age[0].upper() + age[1:]},
        {"name": "Background", "text": background[0].upper() + background[1:] + f"; the classical direction of your 7th sign is the {DIRECTION[elem]}"},
        {"name": "Likely field of work", "text": cap(" or ".join(spouse_w))},
        {"name": "How you meet", "text": meet[0].upper() + meet[1:]},
    ]
    sections = [
        {"title": "Love or arranged?", "items": [style + "."] + [x[0].upper() + x[1:] + "." for x in lv_why + ar_why]},
        {"title": "Your marriage chart (Navamsa) and Upapada", "items": [
            f"Navamsa (D9) 7th house: {SIGNS[d9_7]}, ruled by {SIGN_LORDS[d9_7]}: the long-term quality of marriage is "
            f"{PARTNER_BY_SIGN[SIGNS[d9_7]]}.",
            f"Venus, the planet of love, is {dig_text(c, VENUS)}, in your {nth(c.P[VENUS]['house'])} house"
            + (" and combust, so affection can be shy to show." if c.P[VENUS].get("combust") else "."),
            f"Upapada Lagna (the Jaimini marriage point): {SIGNS[ul]}; {ul2_txt}.",
            f"Darakaraka (the Jaimini spouse planet): {dk}, which describes a {NATURE[dk]} partner.",
        ]},
        {"title": "Mangal dosha check", "items": [mangal["text"]]},
        {"title": "What to nurture", "items": _nurture(c, l7)},
    ]
    ev = [f"7th lord {l7} in house {c.P[l7]['house']} ({c.conds[l7]['dignity']}); 5th lord {l5}; occupants of 7th {', '.join(occ7) or 'none'}",
          f"KP 7th cusp sub lord {j['csl']} signifies {c.kp_signifies(j['csl'])}; four-step grade {j['score']}",
          f"Darakaraka {dk}; Upapada {SIGNS[ul]}; D9 7th {SIGNS[d9_7]}"]
    return {"area": "love", "headline": f"Drawn to someone {PARTNER_BY_SIGN[s7].split(',')[0]} and {PARTNER_BY_SIGN[s7].split(' and ')[-1]}",
            "summary": [x for x in summary if x], "ranked": partner, "ranked_title": "Your future partner",
            "type": None, "windows": windows, "timeline": [_tl(r, "love") for r in timeline], "sections": sections,
            "evidence": ev, "promise": round(promise, 2), "married_note": "Already married? These windows are periods of "
            "closeness, family growth and renewed commitment."}


def _spouse_field(c: Ctx) -> list[str]:
    """The partner's career: the 10th from the 7th, i.e. your 4th house, its lord and occupants."""
    pl = [c.lord(4)] + c.occupants(4)
    scores = []
    for name, coef, _els, _ex in PROFESSIONS:
        scores.append((sum(coef.get(p, 0) * (2 if i == 0 else 1.5) for i, p in enumerate(pl)), name))
    scores.sort(reverse=True)
    return [low(n) for _, n in scores[:2]]


def _nurture(c: Ctx, l7: str) -> list[str]:
    out = []
    occ = c.occupants(7)
    tips = {SATURN: "Saturn in your 7th house: commitment is serious and lasting; make time for warmth, not only duty.",
            MARS: "Mars in your 7th house: passion and arguments both run high; agree on how you disagree.",
            RAHU: "Rahu in your 7th house: an unconventional bond; keep expectations clear and honest.",
            KETU: "Ketu in your 7th house: you can seem detached; share feelings openly.",
            SUN: "the Sun in your 7th house: two strong egos; let each other lead in different areas."}
    for p in occ:
        if p in tips:
            out.append(tips[p][0].upper() + tips[p][1:])
    if c.P[l7]["house"] in (6, 8, 12):
        out.append(f"Your 7th lord sits in the {nth(c.P[l7]['house'])} house: give the relationship priority over work and "
                   "outside stress.")
    if c.P[VENUS].get("combust") or c.conds[VENUS]["dignity"] == "debilitated":
        out.append("Venus needs support in your chart: small, regular gestures of affection matter more than big ones.")
    return out or ["Your 7th house is free of heavy afflictions: kindness and good timing are all it needs."]


# ============================================================================== public API

def readings(natal: dict, now: datetime | None = None) -> dict:
    c = Ctx(natal, now)
    return {"career": career(c), "money": money(c), "love": love(c)}


def teaser(r: dict) -> dict:
    """What the free plan sees: the overview, the top items by name and when the next window opens (month only)."""
    ws = r["windows"]
    prefer = {"love": "marriage"}.get(r["area"])
    nxt = next((w for w in ws if any(i["kind"] == prefer for i in w["items"])), ws[0] if ws else None)
    label = next((i["label"] for i in nxt["items"] if i["kind"] == prefer), nxt["label"]) if nxt else None
    return {"area": r["area"], "headline": r["headline"], "summary": r["summary"][:2], "locked": True,
            "ranked_title": r["ranked_title"], "ranked": [{"name": x["name"]} for x in r["ranked"][:3]],
            "next_window": {"label": label, "month": month(nxt["start"]), "open_now": nxt["open_now"]} if nxt else None,
            "sections": [{"title": s["title"]} for s in r["sections"]]}
