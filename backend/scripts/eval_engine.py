"""Evaluate the question engine on a bank of real-world questions across many charts.

Runs without any API key: it checks the deterministic part (routing fallback, date finding, the five pillars,
evidence, timing windows, sensitivity flags, determinism, speed). The language model only writes the answer
on top of this, and its citations are checked in code (engine/oracle.check).

    cd backend && python3 scripts/eval_engine.py            # summary
    python3 scripts/eval_engine.py --verbose                # every scenario
"""
from __future__ import annotations

import collections
import statistics
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from engine import oracle, prashna  # noqa: E402
from engine.questions import TOPICS, classify, find_date  # noqa: E402
from handlers.charts import natal_from_birth  # noqa: E402

CHARTS = [
    ("Mumbai 1990", "1990-08-15", "06:30:00", 19.076, 72.8777, "Asia/Kolkata"),
    ("Delhi 1985", "1985-01-26", "23:10:00", 28.6139, 77.2090, "Asia/Kolkata"),
    ("Chennai 1978", "1978-11-03", "04:45:00", 13.0827, 80.2707, "Asia/Kolkata"),
    ("Kolkata 1996", "1996-04-14", "12:05:00", 22.5726, 88.3639, "Asia/Kolkata"),
    ("Ahmedabad 1994", "1994-08-21", "06:35:00", 23.0225, 72.5714, "Asia/Kolkata"),
    ("Bengaluru 2002", "2002-02-19", "17:40:00", 12.9716, 77.5946, "Asia/Kolkata"),
    ("Jaipur 1962", "1962-06-30", "09:20:00", 26.9124, 75.7873, "Asia/Kolkata"),
    ("London 1988", "1988-10-09", "14:15:00", 51.5072, -0.1276, "Europe/London"),
    ("New York 1975", "1975-03-22", "08:00:00", 40.7128, -74.0060, "America/New_York"),
    ("Sydney 1999", "1999-12-31", "21:30:00", -33.8688, 151.2093, "Australia/Sydney"),
    ("Dubai 2005", "2005-07-07", "03:15:00", 25.2048, 55.2708, "Asia/Dubai"),
    ("Toronto 1958", "1958-01-11", "19:50:00", 43.6532, -79.3832, "America/Toronto"),
]

# (question, expected topic, target date if the question names one)
BANK = [
    ("I have an exam on 2027-03-20. What does my chart say, will I pass?", "exam", "2027-03-20"),
    ("Will I clear my CA final exam this May?", "exam", None),
    ("My board exam results come out next month, will I get good marks?", "exam", None),
    ("Will I crack UPSC this year?", "competitive_exam", None),
    ("I have a bank PO interview on 2027-02-10, will I be selected?", "competitive_exam", "2027-02-10"),
    ("Should I do a master's degree abroad or start working?", "education", None),
    ("Will I get admission to a good college for my MBA?", "education", None),
    ("Will I get a job this year?", "job", None),
    ("When will I get a government job?", "job", None),
    ("Will I get promoted at work in the next six months?", "promotion", None),
    ("Should I change my job now or wait?", "job_change", None),
    ("I got an offer from another company. Should I resign and switch?", "job_change", None),
    ("Should I start my own business?", "business", None),
    ("Will my restaurant business be profitable?", "business", None),
    ("A businessman I know has offered me a partnership. Should I take it or leave it?", "partnership", None),
    ("Is it a good idea to go into partnership with my cousin?", "partnership", None),
    ("Should I invest in the stock market this year?", "investment", None),
    ("Will my investment in crypto give returns?", "investment", None),
    ("When will my financial situation improve?", "money", None),
    ("Will I get my stuck money back from a friend?", "money", None),
    ("Will my home loan be approved?", "loan", None),
    ("When will I be free of my debts?", "loan", None),
    ("Is this a good year to buy a house?", "property", None),
    ("Should I buy the flat I saw on 2027-01-15?", "property", "2027-01-15"),
    ("Should I buy a new car this month?", "vehicle", None),
    ("When will I get married?", "marriage", None),
    ("Will I have a love marriage or arranged marriage?", "marriage", None),
    ("Will my relationship with my girlfriend last?", "relationship", None),
    ("Will my ex come back?", "relationship", None),
    ("When will we have a child?", "children", None),
    ("Will I conceive this year?", "children", None),
    ("Will my health improve after the surgery?", "health", None),
    ("I have been ill for months, when will I recover?", "health", None),
    ("Will my visa for Canada be approved?", "travel_abroad", None),
    ("Will I settle abroad?", "settle_abroad", None),
    ("Can I get permanent residence in Australia?", "settle_abroad", None),
    ("I have a court hearing on 2027-04-05. Will I win the case?", "litigation", "2027-04-05"),
    ("Will the property dispute with my brother be settled in my favour?", "litigation", None),
    ("I lost my gold chain, will I find it?", "lost_item", None),
    ("Where is my career heading overall?", "job", None),
    ("What does the coming year hold for me?", "general", None),
    ("Shaadi kab hogi meri?", "marriage", None),
    ("Kya mujhe naukri milegi is saal?", "job", None),
]

PILLARS = ("natal", "kp", "dasha", "transit", "prashna")


def run(verbose: bool = False) -> int:
    asked_at = datetime(2026, 12, 12, 13, 0, tzinfo=ZoneInfo("Asia/Kolkata"))
    natals = {}
    for name, d, t, lat, lon, tz in CHARTS:
        natals[name] = natal_from_birth({"name": name, "date": d, "time": t, "place": name, "latitude": lat, "longitude": lon,
                                          "timezone": tz, "ayanamsa": "lahiri"})
    problems: list[str] = []
    routed_ok = 0
    labels = collections.Counter()
    confs = collections.Counter()
    agree_n = collections.Counter()
    pillar_signs = {k: collections.Counter() for k in PILLARS}
    windows_needed = windows_found = 0
    dossier_len = []
    timings = []
    by_topic = collections.defaultdict(list)

    for q, want, date in BANK:
        got = classify(q)
        if got == want:
            routed_ok += 1
        else:
            problems.append(f"routing fallback: '{q}' -> {got}, expected {want}")
        if date and find_date(q) != date:
            problems.append(f"date finder missed {date} in '{q}'")

    for ci, (cname, natal) in enumerate(natals.items()):
        tz = ZoneInfo(natal["birth"]["timezone"])
        for qi, (q, topic, date) in enumerate(BANK):
            target = datetime.fromisoformat(date).replace(hour=10, tzinfo=tz) if date else None
            # every scenario is asked at its own moment, so the Prashna and transit pillars are not all one sky
            when = asked_at + timedelta(days=(ci * 7 + qi * 3) % 40, hours=(ci * 5 + qi) % 13)
            t0 = time.perf_counter()
            try:
                a = prashna.analyse(natal, q, topic, target=target, asked_at=when)
            except Exception as exc:  # noqa: BLE001
                problems.append(f"CRASH {cname} / {topic}: {exc!r}")
                continue
            timings.append(time.perf_counter() - t0)
            ids = [e["id"] for e in a["evidence"]]
            if len(ids) != len(set(ids)):
                problems.append(f"duplicate evidence ids {cname}/{topic}")
            for k in PILLARS:
                p = a["pillars"][k]
                if not p["evidence"]:
                    problems.append(f"empty pillar {k}: {cname}/{topic}")
                if not -2.0001 <= p["score"] <= 2.0001:
                    problems.append(f"pillar {k} score out of range {p['score']}: {cname}/{topic}")
                pillar_signs[k]["+" if p["score"] > 0.4 else "-" if p["score"] < -0.4 else "0"] += 1
            wsum = sum(a["pillars"][k]["weight"] for k in PILLARS)
            if abs(wsum - 1) > 0.005:
                problems.append(f"weights sum {wsum} {cname}/{topic}")
            c = a["consensus"]
            labels[c["label"]] += 1
            confs[c["confidence"]] += 1
            agree_n[len(c["agreeing_pillars"])] += 1
            by_topic[topic].append(c["score"])
            t = TOPICS[topic]
            if t.kind in ("timing", "yes_no") and not target:
                windows_needed += 1
                if a["timing_windows"]:
                    windows_found += 1
                ws = a["timing_windows"]
                if any(ws[i]["start"] > ws[i + 1]["start"] for i in range(len(ws) - 1)):
                    problems.append(f"windows not sorted {cname}/{topic}")
            text = oracle.dossier_with_windows(prashna.dossier(a, natal), a)
            dossier_len.append(len(text))
            if len(text) > 16000:
                problems.append(f"dossier too long ({len(text)}) {cname}/{topic}")
            for i in range(len(a["timing_windows"])):
                if f"[W{i + 1}]" not in text:
                    problems.append(f"window W{i + 1} not tagged in dossier {cname}/{topic}")
            fb = oracle.fallback_answer(a)
            fake = oracle.Answer.model_validate({k: v for k, v in fb.items() if k != "engine_only"})
            bad = oracle.check(fake, a)
            if bad:
                problems.append(f"engine-only answer fails its own check {cname}/{topic}: {bad[:2]}")
            if verbose:
                print(f"{cname:15} {topic:17} {c['label']:22} {c['score']:+.2f} {c['confidence']:6} "
                      + " ".join(f"{k[:2]}{a['pillars'][k]['score']:+.1f}" for k in PILLARS)
                      + f"  W{len(a['timing_windows'])}")

    # determinism
    n0 = natals["Mumbai 1990"]
    a1 = prashna.analyse(n0, BANK[0][0], "exam", target=None, asked_at=asked_at)
    a2 = prashna.analyse(n0, BANK[0][0], "exam", target=None, asked_at=asked_at)
    if a1["consensus"] != a2["consensus"] or a1["evidence"] != a2["evidence"]:
        problems.append("analysis is not deterministic")

    total = sum(labels.values())
    print(f"scenarios: {total} ({len(CHARTS)} charts x {len(BANK)} questions)")
    print(f"routing fallback accuracy: {routed_ok}/{len(BANK)}")
    print("verdicts: " + ", ".join(f"{k} {v} ({v * 100 // total}%)" for k, v in labels.most_common()))
    print("confidence: " + ", ".join(f"{k} {v}" for k, v in confs.most_common())
          + " | pillars agreeing: " + ", ".join(f"{k}:{v}" for k, v in sorted(agree_n.items())))
    print("pillar leanings (+ / 0 / -): " + "; ".join(f"{k} {s['+']}/{s['0']}/{s['-']}" for k, s in pillar_signs.items()))
    print(f"timing windows found: {windows_found}/{windows_needed}")
    print(f"dossier chars: median {int(statistics.median(dossier_len))}, max {max(dossier_len)}")
    print(f"analysis time: median {statistics.median(timings) * 1000:.0f} ms, max {max(timings) * 1000:.0f} ms")
    print("mean score by topic: " + ", ".join(f"{k} {statistics.mean(v):+.2f}" for k, v in sorted(by_topic.items())))
    if labels and labels.most_common(1)[0][1] / total > 0.7:
        problems.append(f"verdicts are degenerate: {labels.most_common(1)[0][0]} in over 70% of scenarios")
    if windows_needed and windows_found / windows_needed < 0.8:
        problems.append(f"timing windows missing too often ({windows_found}/{windows_needed})")
    print(f"\nPROBLEMS ({len(problems)}):")
    for p in problems[:60]:
        print(" -", p)
    return len(problems)


if __name__ == "__main__":
    sys.exit(1 if run("--verbose" in sys.argv) else 0)
