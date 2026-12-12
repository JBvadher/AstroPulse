"""Recompute the population baselines in engine/calibration.py.

    cd backend && python3 scripts/calibrate.py [--charts 400]

Draws random births (1950-2010, cities across India and a few abroad, seeded so the result is repeatable),
measures the average raw strength of every planet and house, then the mean and spread of every pillar for
every question topic (with random moments of asking and, for some, a dated event), then the spread of the
weighted consensus, and writes them to engine/calibration.py. Planets are centred first, then houses (a house
uses its lord's centred strength), then the pillars, then the consensus. The KP pillar is reported but left
on its classical scale.
"""
from __future__ import annotations

import random
import statistics
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from engine import calibration, prashna  # noqa: E402
from engine import ephemeris as eph  # noqa: E402
from engine.constants import JUPITER, MARS, MERCURY, PLANETS, SATURN, VENUS  # noqa: E402
from engine.questions import TOPICS  # noqa: E402
from engine.strength import compound_relations, graha_yuddha, house_condition, planet_condition  # noqa: E402
from handlers.charts import natal_from_birth  # noqa: E402

CITIES = [
    (19.076, 72.8777, "Asia/Kolkata"), (28.6139, 77.2090, "Asia/Kolkata"), (13.0827, 80.2707, "Asia/Kolkata"),
    (22.5726, 88.3639, "Asia/Kolkata"), (23.0225, 72.5714, "Asia/Kolkata"), (12.9716, 77.5946, "Asia/Kolkata"),
    (26.9124, 75.7873, "Asia/Kolkata"), (17.3850, 78.4867, "Asia/Kolkata"), (21.1702, 72.8311, "Asia/Kolkata"),
    (30.7333, 76.7794, "Asia/Kolkata"), (51.5072, -0.1276, "Europe/London"), (40.7128, -74.0060, "America/New_York"),
]


def charts(n: int, seed: int = 20261212) -> list[dict]:
    rnd = random.Random(seed)
    out = []
    for _ in range(n):
        lat, lon, tz = rnd.choice(CITIES)
        y, m, d = rnd.randint(1950, 2010), rnd.randint(1, 12), rnd.randint(1, 28)
        out.append(natal_from_birth({"name": "x", "date": f"{y}-{m:02d}-{d:02d}",
                                     "time": f"{rnd.randint(0, 23):02d}:{rnd.randint(0, 59):02d}:00", "place": "x",
                                     "latitude": lat, "longitude": lon, "timezone": tz, "ayanamsa": "lahiri"}))
    return out


def conditions(natal: dict) -> dict:
    P = natal["planets"]
    rel = compound_relations({p: P[p]["sign_index"] for p in PLANETS})
    jd = float(natal["birth"]["julian_day_ut"])
    lat_by = {p: eph.position(jd, p, natal.get("ayanamsa", "lahiri"))[1] for p in (MARS, MERCURY, JUPITER, VENUS, SATURN)}
    wars = graha_yuddha({p: P[p]["longitude"] for p in PLANETS}, lat_by)
    return {p: planet_condition(p, natal, rel, wars) for p in PLANETS}


def main(n: int) -> None:
    sample = charts(n)
    calibration.PLANET_MEAN, calibration.HOUSE_MEAN, calibration.NATAL_MEAN = {}, {}, {}
    calibration.PILLAR_STATS, calibration.CONSENSUS_SD = {}, 0.0
    raw = {p: [] for p in PLANETS}
    for natal in sample:
        for p, c in conditions(natal).items():
            raw[p].append(c["score"])
    calibration.PLANET_MEAN = {p: round(statistics.mean(v), 2) for p, v in raw.items()}
    hraw = {h: [] for h in range(1, 13)}
    for natal in sample:
        conds = conditions(natal)
        for h in range(1, 13):
            hraw[h].append(house_condition(h, natal, conds)["score"])
    calibration.HOUSE_MEAN = {h: round(statistics.mean(v), 2) for h, v in hraw.items()}
    rnd = random.Random(7)
    base = datetime(2024, 1, 1, tzinfo=ZoneInfo("Asia/Kolkata"))
    moments = []
    for _ in sample:  # one random moment of asking per chart, a dated event for 40% of questions
        asked = base + timedelta(days=rnd.uniform(0, 6 * 365), hours=rnd.uniform(7, 23))
        moments.append([(asked, asked + timedelta(days=rnd.uniform(3, 150)) if rnd.random() < 0.4 else None)
                        for _ in TOPICS])
    raw: dict[str, dict[str, list[float]]] = {}

    def add(name: str, key: str, v: float) -> None:
        raw.setdefault(name, {}).setdefault(key, []).append(v)

    for natal, ms in zip(sample, moments):
        for k, (asked, target) in zip(TOPICS, ms):
            a = prashna.analyse(natal, "calibration", k, asked_at=asked, target=target)
            pl = a["pillars"]
            add("natal", k, pl["natal"]["score"])
            add("kp", k, pl["kp"]["score"])
            add("prashna", k, pl["prashna"]["score"])
            add("dasha" if target else "dasha_now", k, pl["dasha"]["score"])
            add("transit" if target else "transit_now", k, pl["transit"]["score"])
    stats = {name: {k: (round(statistics.mean(v), 3), round(statistics.pstdev(v), 3)) for k, v in by.items()}
             for name, by in raw.items()}
    kp_report = stats.pop("kp")
    calibration.PILLAR_STATS = stats
    cons = []
    for natal, ms in zip(sample, moments):
        for k, (asked, target) in zip(TOPICS, ms):
            cons.append(prashna.analyse(natal, "calibration", k, asked_at=asked, target=target)["consensus"]["score"])
    calibration.CONSENSUS_SD = round(statistics.pstdev(cons), 3)
    print("KP pillar (classical scale, not centred) mean/sd by topic:",
          ", ".join(f"{k} {m:+.2f}/{sd:.2f}" for k, (m, sd) in kp_report.items()))
    print(f"consensus before scaling: mean {statistics.mean(cons):+.3f}, sd {calibration.CONSENSUS_SD}")

    head = calibration.__doc__.strip()
    body = (f'"""{head}\n"""\n'
            f'SAMPLE = "{n} random charts, 1950-2010, {len(CITIES)} cities, seed 20261212, Lahiri"\n'
            f"PLANET_MEAN: dict[str, float] = {calibration.PLANET_MEAN!r}\n"
            f"HOUSE_MEAN: dict[int, float] = {calibration.HOUSE_MEAN!r}\n"
            f"# (mean, standard deviation) of each pillar's raw score by question topic\n"
            f"PILLAR_STATS: dict[str, dict[str, tuple[float, float]]] = {calibration.PILLAR_STATS!r}\n"
            f"CONSENSUS_SD: float = {calibration.CONSENSUS_SD!r}\n")
    (ROOT / "src" / "engine" / "calibration.py").write_text(body)
    print(body[:1500])


if __name__ == "__main__":
    n = int(sys.argv[sys.argv.index("--charts") + 1]) if "--charts" in sys.argv else 400
    main(n)
