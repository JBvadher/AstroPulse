"""Charts for the browser tests, computed by the real backend engine for made-up people (never real customers).

Usage: python3 e2e/make_fixtures.py OUT_DIR

Writes OUT_DIR/people.json: for each test person, their login, birth details and the blueprint the API would send on
their plan. It also checks that no person's identifying details appear anywhere in another person's chart, so the
isolation test can search the page for them.
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "backend", "src"))

from handlers.charts import blueprint_response, natal_from_birth  # noqa: E402

# Made-up people. The markers are what must never appear on screen or in storage while someone else is signed in.
PEOPLE = {
    "tamsin": {
        "email": "tamsin@example.com", "level": "premium",
        "birth": {"name": "Tamsin Quill", "date": "1991-03-21", "time": "06:10:00", "place": "Nashik, Maharashtra, India",
                  "latitude": 19.9975, "longitude": 73.7898, "timezone": "Asia/Kolkata", "ayanamsa": "lahiri"},
        "markers": ["Tamsin", "Quill", "tamsin@example.com", "Nashik"],
    },
    "oskar": {
        "email": "oskar@example.com", "level": "free",
        "birth": {"name": "Oskar Fenwick", "date": "1984-11-02", "time": "22:45:00", "place": "Kochi, Kerala, India",
                  "latitude": 9.9312, "longitude": 76.2673, "timezone": "Asia/Kolkata", "ayanamsa": "lahiri"},
        "markers": ["Oskar", "Fenwick", "oskar@example.com", "Kochi"],
    },
}


def main(out_dir: str) -> None:
    now = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    out = {}
    for key, p in PEOPLE.items():
        bp = blueprint_response(natal_from_birth(p["birth"]), now, level=p["level"])
        out[key] = {**p, "blueprint": bp}
    for key, p in out.items():
        for other, q in out.items():
            if other == key:
                continue
            text = json.dumps(q["blueprint"]) + json.dumps(q["birth"]) + q["email"]
            clash = [m for m in p["markers"] if m.lower() in text.lower()]
            if clash:
                raise SystemExit(f"{key}'s markers {clash} appear in {other}'s data; pick other made-up details")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "people.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, default=str)
    print(f"fixtures: {', '.join(out)} -> {out_dir}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), ".fixtures"))
