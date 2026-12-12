"""Question topics: which houses, karakas, vargas and KP rules decide each kind
of question.

KP house groups follow the KP Readers and standard KP practice: a matter is
promised when the sub lord of its main cusp signifies the favourable houses,
and denied when it signifies the houses 12th to them (the 12th from any house
negates it), plus obstacle houses named in the rule. Where the KP literature
gives a specific list it is used as is (education: K.S. Krishnamurti,
"KP and Education": favourable 4, 9, 11 with 6 for success in examinations;
detrimental 3, 5, 8).

The keyword classifier is only a fallback; the chat uses the language model
to classify and extract dates, with this table as the allowed answer set.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .constants import JUPITER, KETU, MARS, MERCURY, MOON, RAHU, SATURN, SUN, VENUS


@dataclass(frozen=True)
class Topic:
    key: str
    label: str
    kp_cusp: int                       # main cusp whose sub lord decides
    kp_support: tuple[int, ...]        # further cusps to confirm
    yes: frozenset[int]                # favourable houses (KP and Parashari)
    deny: frozenset[int]               # houses that negate the matter
    houses: tuple[int, ...]            # Parashari houses to weigh, main first
    karakas: tuple[str, ...]
    vargas: tuple[int, ...]
    transit_focus: tuple[str, ...]     # slow planets whose transit matters most
    muhurta: str                       # nakshatra class wanted for the event
    kind: str = "yes_no"               # yes_no | timing | advice | describe
    rule_note: str = ""
    keywords: tuple[str, ...] = field(default_factory=tuple)


def _t(**kw) -> Topic:
    kw["yes"] = frozenset(kw["yes"])
    kw["deny"] = frozenset(kw["deny"])
    return Topic(**kw)


TOPICS: dict[str, Topic] = {t.key: t for t in [
    _t(key="exam", label="Passing an examination", kp_cusp=4, kp_support=(11, 9), yes={4, 9, 11, 6},
       deny={3, 5, 8, 12}, houses=(4, 5, 9, 11, 6), karakas=(MERCURY, JUPITER), vargas=(24, 9),
       transit_focus=(JUPITER, SATURN, MERCURY), muhurta="Kshipra",
       rule_note="KP: 4th cusp sub lord for education, 11th for fulfilment; 4, 9, 11 favour, 6 gives success in "
                 "examinations; 3, 5, 8 (12th from 4, 6, 9) and 12 spoil (Krishnamurti, KP and Education).",
       keywords=("exam", "pass", "result", "marks", "test", "board", "semester", "paper", "grade", "fail", "pariksha",
                 "clear my", "final exam")),
    _t(key="competitive_exam", label="Competitive / government exam or selection", kp_cusp=6, kp_support=(11, 10, 1),
       yes={1, 6, 10, 11}, deny={5, 8, 12}, houses=(6, 10, 11, 5, 4, 9), karakas=(SUN, SATURN, MERCURY, JUPITER),
       vargas=(24, 10), transit_focus=(JUPITER, SATURN, SUN), muhurta="Kshipra",
       rule_note="KP: competitions are won when the 6th cusp sub lord signifies 1, 6, 10, 11; 5, 8, 12 favour the "
                 "rivals. Sun and Saturn link the result to government service.",
       keywords=("upsc", "ssc", "gpsc", "neet", "jee", "cat", "gate", "ias", "ips", "selection", "entrance",
                 "competitive", "government exam", "govt exam", "rank", "interview", "bank exam", "psc")),
    _t(key="education", label="Admission or higher studies", kp_cusp=4, kp_support=(9, 11), yes={2, 4, 9, 11},
       deny={3, 5, 8}, houses=(4, 9, 5, 11), karakas=(JUPITER, MERCURY), vargas=(24,),
       transit_focus=(JUPITER, SATURN), muhurta="Kshipra",
       rule_note="KP: 2, 4, 9, 10, 11 favour education; 3, 5, 8 interrupt it. 9 with 12 shows study abroad.",
       keywords=("admission", "college", "university", "masters", "mba", "phd", "study", "course", "degree")),
    _t(key="job", label="Getting a job or an offer", kp_cusp=10, kp_support=(6, 11, 2), yes={2, 6, 10, 11},
       deny={1, 5, 9, 8, 12}, houses=(10, 6, 2, 11), karakas=(SATURN, SUN, MERCURY), vargas=(10,),
       transit_focus=(JUPITER, SATURN), muhurta="Kshipra",
       rule_note="KP: service is promised when the 10th cusp sub lord signifies 2, 6, 10, 11; 1, 5, 9 (12th from "
                 "2, 6, 10) end or deny it; 8 and 12 bring obstacles.",
       keywords=("job", "offer", "hired", "placement", "employment", "work", "joining", "recruit", "vacancy", "naukri",
                 "career", "government job", "sarkari")),
    _t(key="promotion", label="Promotion or raise", kp_cusp=10, kp_support=(6, 11), yes={2, 6, 10, 11},
       deny={1, 5, 9, 8, 12}, houses=(10, 11, 6, 2), karakas=(SUN, SATURN, JUPITER), vargas=(10,),
       transit_focus=(JUPITER, SATURN), muhurta="Kshipra",
       rule_note="KP: 6th and 10th cusp sub lords signifying 2, 6, 10, 11 give promotion.",
       keywords=("promot", "raise", "increment", "hike", "appraisal", "senior", "manager", "get promoted")),
    _t(key="job_change", label="Changing or leaving a job", kp_cusp=10, kp_support=(6, 11, 3), yes={2, 3, 6, 10, 11},
       deny={8, 12}, houses=(10, 3, 12, 6, 11), karakas=(SATURN, MERCURY, RAHU), vargas=(10,),
       transit_focus=(JUPITER, SATURN, RAHU), muhurta="Chara",
       rule_note="Leaving the current post needs 5 and 9 (12th from 6 and 10); joining the new one needs 2, 6, 10, "
                 "11; 3 shows the move and the new contract. Both must be active together.",
       keywords=("switch", "change job", "change my job", "job change", "changing job", "resign", "quit", "new company",
                 "another company", "transfer", "leave my job")),
    _t(key="business", label="Starting or growing a business", kp_cusp=10, kp_support=(7, 11, 2), yes={2, 7, 10, 11},
       deny={5, 8, 12}, houses=(10, 7, 11, 2, 3), karakas=(MERCURY, JUPITER), vargas=(10, 2),
       transit_focus=(JUPITER, SATURN), muhurta="Dhruva",
       rule_note="KP: 1, 2, 7, 10, 11 favour business (7 trade, 10 profession, 11 gains, 2 money); links to 5, 8, 12 "
                 "show losses.",
       keywords=("business", "startup", "shop", "venture", "firm", "launch", "factory", "trade", "vyapar", "dhandha",
                 "own business", "restaurant")),
    _t(key="partnership", label="A business partnership or deal", kp_cusp=7, kp_support=(11, 10), yes={7, 11, 2, 10, 5},
       deny={6, 8, 12}, houses=(7, 11, 10, 3, 2), karakas=(MERCURY, JUPITER, VENUS), vargas=(9, 10),
       transit_focus=(JUPITER, SATURN, RAHU), muhurta="Dhruva",
       rule_note="KP: the 7th cusp sub lord signifying 7, 11 (with 2, 10) gives a profitable partnership, 5 with 11 a "
                 "lasting one; 6 and 12 break it, 8 brings hidden problems or the partner gains at your cost.",
       keywords=("partner", "partnership", "deal", "collaborat", "joint venture", "co-founder", "agreement",
                 "contract", "offer from")),
    _t(key="investment", label="Investment, stocks or speculation", kp_cusp=5, kp_support=(11, 2), yes={2, 5, 11},
       deny={8, 12}, houses=(5, 11, 2, 8), karakas=(JUPITER, RAHU, MERCURY), vargas=(2,),
       transit_focus=(JUPITER, SATURN, RAHU), muhurta="Kshipra",
       rule_note="KP: the 5th cusp sub lord signifying 2, 5, 11 gives speculative gain; 8 and 12 give losses.",
       keywords=("stock", "share", "invest", "crypto", "trading", "lottery", "mutual fund", "speculat", "bitcoin")),
    _t(key="money", label="Money, income or a payment", kp_cusp=2, kp_support=(11, 6), yes={2, 6, 10, 11},
       deny={8, 12}, houses=(2, 11, 10, 9), karakas=(JUPITER, VENUS), vargas=(2,),
       transit_focus=(JUPITER, SATURN), muhurta="Kshipra",
       rule_note="KP: 2, 6, 10, 11 bring money; 8 and 12 drain it.",
       keywords=("money", "income", "salary", "payment", "dues", "refund", "wealth", "rich", "financ", "profit", "paisa",
                 "money back", "stuck money")),
    _t(key="loan", label="Getting a loan", kp_cusp=6, kp_support=(2, 11), yes={2, 6, 11}, deny={5, 8, 12},
       houses=(6, 2, 11, 8), karakas=(SATURN, MARS), vargas=(2,), transit_focus=(JUPITER, SATURN),
       muhurta="Chara", rule_note="KP: borrowing is the 6th; 2, 6, 11 give the loan; 5 (12th from 6), 8, 12 deny.",
       keywords=("loan", "mortgage", "borrow", "emi", "credit", "debt", "debts", "home loan", "loan approved",
                 "free of debt", "karz", "karza")),
    _t(key="property", label="Buying a house, flat or land", kp_cusp=4, kp_support=(11, 12), yes={4, 11, 12},
       deny={3, 5, 10}, houses=(4, 11, 12, 2), karakas=(MARS, VENUS, SATURN), vargas=(4,),
       transit_focus=(JUPITER, SATURN, MARS), muhurta="Dhruva",
       rule_note="KP: purchase when the 4th cusp sub lord signifies 4, 11, 12 (12 = the money spent); 3, 5, 10 "
                 "(12th from 4, 6, 11) show a sale or failure to buy.",
       keywords=("house", "flat", "property", "land", "plot", "apartment", "real estate", "buy a home", "ghar",
                 "buy a house")),
    _t(key="vehicle", label="Buying a vehicle", kp_cusp=4, kp_support=(11,), yes={4, 11, 12}, deny={3, 8},
       houses=(4, 11), karakas=(VENUS,), vargas=(16,), transit_focus=(JUPITER, SATURN, VENUS), muhurta="Chara",
       rule_note="KP: vehicles are 4th-house matters; 4, 11 (and 12 for the spending) give the purchase.",
       keywords=("car", "bike", "vehicle", "scooter", "new car")),
    _t(key="marriage", label="Marriage", kp_cusp=7, kp_support=(2, 11), yes={2, 7, 11}, deny={1, 6, 10},
       houses=(7, 2, 11, 5, 8), karakas=(VENUS, JUPITER), vargas=(9,), transit_focus=(JUPITER, SATURN),
       muhurta="Dhruva", kind="timing",
       rule_note="KP: the 7th cusp sub lord signifying 2, 7, 11 promises marriage; 1, 6, 10 (12th from 2, 7, 11) "
                 "deny or delay; 5 with 7 shows a love marriage.",
       keywords=("marriage", "marry", "married", "marri", "wedding", "spouse", "husband", "wife", "rishta", "match", "shaadi",
                 "vivah", "love marriage", "arranged marriage")),
    _t(key="relationship", label="A love relationship", kp_cusp=5, kp_support=(7, 11), yes={5, 7, 11, 2},
       deny={1, 6, 10, 12}, houses=(5, 7, 11), karakas=(VENUS, MOON), vargas=(9,),
       transit_focus=(JUPITER, SATURN, VENUS), muhurta="Mridu",
       rule_note="KP: romance is the 5th; 5, 7, 11 sustain it and lead to commitment; 6 and 12 separate.",
       keywords=("love", "relationship", "girlfriend", "boyfriend", "crush", "propose", "breakup", "ex", "pyaar",
                 "come back")),
    _t(key="children", label="Children / childbirth", kp_cusp=5, kp_support=(2, 11), yes={2, 5, 11}, deny={1, 4, 10},
       houses=(5, 9, 2, 11), karakas=(JUPITER,), vargas=(7,), transit_focus=(JUPITER, SATURN), muhurta="Dhruva",
       kind="timing",
       rule_note="KP: the 5th cusp sub lord signifying 2, 5, 11 promises children; 1, 4, 10 (12th from 2, 5, 11) "
                 "deny or delay.",
       keywords=("child", "baby", "pregnan", "conceive", "son", "daughter", "kids", "ivf", "santan", "bachcha")),
    _t(key="health", label="Health and recovery", kp_cusp=1, kp_support=(6, 11), yes={1, 5, 11}, deny={6, 8, 12},
       houses=(1, 6, 8, 12), karakas=(SUN, MOON, SATURN), vargas=(30,), transit_focus=(SATURN, JUPITER, RAHU),
       muhurta="Kshipra",
       rule_note="KP: recovery when the 1st (and 11th) cusp sub lord signifies 1, 5, 11 (12th from 6 and 10 and the "
                 "house of relief); 6, 8, 12 prolong illness. Always pair with medical advice.",
       keywords=("health", "disease", "ill", "sick", "recover", "surgery", "operation", "hospital", "pain", "cure",
                 "bimari")),
    _t(key="travel_abroad", label="Going abroad: travel, study or a visa", kp_cusp=12, kp_support=(9, 3, 11),
       yes={3, 9, 12, 11}, deny={4, 8}, houses=(12, 9, 3, 7, 4), karakas=(RAHU, MOON, SATURN), vargas=(4, 9),
       transit_focus=(JUPITER, SATURN, RAHU), muhurta="Chara",
       rule_note="KP: 3 (short trips, documents), 9 (long journeys, visas) and 12 (foreign lands) favour going "
                 "abroad, 11 fulfils the wish; 8 obstructs the journey and 4 (home) holds you back.",
       keywords=("abroad", "visa", "foreign", "usa", "canada", "uk", "australia", "germany", "overseas", "travel",
                 "videsh", "study abroad")),
    _t(key="settle_abroad", label="Settling abroad for good", kp_cusp=12, kp_support=(11, 4),
       yes={12, 3, 9}, deny={4, 8, 2}, houses=(12, 4, 9, 3), karakas=(RAHU, SATURN, MOON), vargas=(4, 9),
       transit_focus=(SATURN, RAHU, JUPITER), muhurta="Chara",
       rule_note="KP: permanent residence abroad needs the 12th cusp sub lord to signify 12 strongly (with 3, 9) and the "
                 "11th to confirm it; signifying 4 (homeland) or 8 blocks settlement and a strong 2nd (family ties at "
                 "home) holds you back. The 4th cusp sub lord signifying 3 or 12 (loss of the homeland) supports leaving.",
       keywords=("settle abroad", "settle", "settling", "permanent residence", "pr", "green card", "citizenship",
                 "immigrat", "move abroad", "relocate", "settle in")),
    _t(key="litigation", label="A court case or dispute", kp_cusp=6, kp_support=(11, 1), yes={1, 6, 10, 11},
       deny={4, 5, 12}, houses=(6, 11, 7, 12), karakas=(MARS, SATURN, SUN), vargas=(30,),
       transit_focus=(SATURN, JUPITER, MARS), muhurta="Tikshna",
       rule_note="KP: the native wins when the 6th cusp sub lord signifies 6, 10, 11 (and 1); 4, 5, 12 favour the "
                 "opponent.",
       keywords=("court", "case", "legal", "lawsuit", "dispute", "police", "fir", "judge", "litigation", "hearing",
                 "win the case", "in my favour", "property dispute", "settled in my favour")),
    _t(key="lost_item", label="Finding a lost item", kp_cusp=11, kp_support=(2, 6), yes={2, 6, 11}, deny={5, 8, 12},
       houses=(2, 11, 4, 6), karakas=(MOON, MERCURY), vargas=(1,), transit_focus=(MOON,), muhurta="Kshipra",
       rule_note="KP: the 11th cusp sub lord signifying 2, 6, 11 recovers the article; 5, 8, 12 mean it is gone.",
       keywords=("lost", "missing", "stolen", "find my", "theft", "misplaced")),
    _t(key="general", label="General life direction", kp_cusp=1, kp_support=(10, 11, 9), yes={1, 9, 10, 11},
       deny={6, 8, 12}, houses=(1, 9, 10, 11), karakas=(SUN, MOON, JUPITER), vargas=(9, 10), transit_focus=(JUPITER, SATURN),
       muhurta="Kshipra", kind="describe",
       rule_note="A broad question: weigh the Lagna, its lord, the running Dasha and the strongest yogas.",
       keywords=("coming year", "my future", "overall", "next year", "this year hold", "life ahead")),
]}

ALL_KEYS = list(TOPICS)


def _hits(keyword: str, q: str) -> int:
    """Phrases score 3, longer words 2 (matched as stems: "marri" finds "married"), short words 1 and only as
    whole words, so "car" does not match "career" and "ill" does not match "will"."""
    k = keyword.strip()
    if " " in k:
        return 3 if re.search(r"\b" + re.escape(k) + r"\b", q) else 0
    if len(k) <= 4:
        return 1 if re.search(r"\b" + re.escape(k) + r"\b", q) else 0
    return 2 if re.search(r"\b" + re.escape(k), q) else 0


def classify(question: str) -> str:
    """Keyword fallback when the model is unavailable."""
    q = " " + question.lower() + " "
    best, score = "general", 0
    for t in TOPICS.values():
        s = sum(_hits(k, q) for k in t.keywords)
        if s > score:
            best, score = t.key, s
    return best


MONTHS = {m: i + 1 for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}
ISO_RE = re.compile(r"\b(20\d\d)-(\d\d)-(\d\d)\b")
DMY_RE = re.compile(r"\b(\d{1,2})[/.-](\d{1,2})[/.-](20\d\d)\b")
DAY_MONTH_RE = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?([a-z]{3,9})\.?(?:,?\s+(20\d\d))?\b")
MONTH_DAY_RE = re.compile(r"\b([a-z]{3,9})\.?\s+(\d{1,2})(?:st|nd|rd|th)?(?:,?\s+(20\d\d))?\b")


def find_date(question: str, today=None) -> str | None:
    """A date written in the question: 2027-03-20, 20/03/2027 (day first, as in India), 20 March, March 20th.
    Without a year, the next such date on or after `today` is used."""
    from datetime import date
    q = question.lower()
    m = ISO_RE.search(q)
    if m:
        try:
            return date(int(m[1]), int(m[2]), int(m[3])).isoformat()
        except ValueError:
            return None
    m = DMY_RE.search(q)
    if m:
        try:
            return date(int(m[3]), int(m[2]), int(m[1])).isoformat()
        except ValueError:
            return None
    today = today or date.today()
    for rx, order in ((DAY_MONTH_RE, "dm"), (MONTH_DAY_RE, "md")):
        for m in rx.finditer(q):
            d_s, mon_s = (m[1], m[2]) if order == "dm" else (m[2], m[1])
            mon = MONTHS.get(mon_s[:3])
            if not mon or (len(mon_s) > 3 and not any(full.startswith(mon_s) for full in (
                    "january", "february", "march", "april", "may", "june", "july", "august", "september",
                    "october", "november", "december", "sept"))):
                continue
            try:
                if m[3]:
                    return date(int(m[3]), mon, int(d_s)).isoformat()
                d = date(today.year, mon, int(d_s))
                return (d if d >= today else date(today.year + 1, mon, int(d_s))).isoformat()
            except ValueError:
                continue
    return None


__all__ = ["TOPICS", "Topic", "classify", "find_date", "ALL_KEYS", "KETU", "SUN"]
