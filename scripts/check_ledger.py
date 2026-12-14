#!/usr/bin/env python3
"""Check that the Astro Pulse requirements ledger is complete (directive section 7).

This checks documentation completeness, not whether the product is correct:

* the directive, CLAUDE.md and every docs/astro file exist, and CLAUDE.md points to the directive and the ledger;
* the directive still contains AP-01 to AP-20, and it matches the sha256 recorded in docs/astro/DECISIONS.md, so any
  change to it shows up in review together with a decision-log entry;
* AP-01 to AP-20 each have exactly one section in the ledger with exactly one valid status;
* every VERIFIED or RELEASED entry cites evidence, and the history line that moved an entry to RELEASED names
  the deployment.

Usage: python scripts/check_ledger.py   (exit code 1 and a list of problems if anything is missing)
"""
from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIRECTIVE = "ASTRO_PULSE_MASTER_DIRECTIVE.md"
LEDGER = "docs/astro/REQUIREMENTS_LEDGER.md"
DECISIONS = "docs/astro/DECISIONS.md"
REQUIRED = [DIRECTIVE, "CLAUDE.md", LEDGER, "docs/astro/SESSION_HANDOFF.md", DECISIONS,
            "docs/astro/KNOWLEDGE_REGISTRY.md", "docs/astro/QUALITY_EVAL.md"]
STATUSES = {"REPORTED", "INVESTIGATING", "PLANNED", "IN_PROGRESS", "BLOCKED", "IMPLEMENTED_UNVERIFIED", "VERIFIED",
            "RELEASED"}
IDS = [f"AP-{n:02d}" for n in range(1, 21)]
EMPTY = {"", "none", "-", "—", "n/a", "tbd", "todo"}


def ledger_sections(text: str) -> dict[str, list[str]]:
    """Each '### AP-NN' heading with its text, up to the next heading of level 2 or 3."""
    out: dict[str, list[str]] = {}
    for part in re.split(r"(?m)^(?=#{2,3} )", text):
        m = re.match(r"### (AP-\d{2})\b", part)
        if m:
            out.setdefault(m.group(1), []).append(part)
    return out


def check(root: Path = ROOT) -> list[str]:
    problems = [f"missing file: {f}" for f in REQUIRED if not (root / f).is_file()]
    if problems:
        return problems

    claude = (root / "CLAUDE.md").read_text(encoding="utf-8")
    problems += [f"CLAUDE.md does not point to {ref}" for ref in (DIRECTIVE, LEDGER) if ref not in claude]

    directive = (root / DIRECTIVE).read_bytes()
    text = directive.decode("utf-8")
    problems += [f"the directive no longer contains {ap}" for ap in IDS if not re.search(rf"(?m)^### {ap}\b", text)]
    recorded = re.findall(r"sha256 `([0-9a-f]{64})`", (root / DECISIONS).read_text(encoding="utf-8"))
    actual = hashlib.sha256(directive).hexdigest()
    if not recorded:
        problems.append(f"{DECISIONS} records no sha256 for the directive")
    elif recorded[-1] != actual:
        problems.append(f"the directive changed (sha256 {actual}); record the owner-approved change in {DECISIONS} "
                        "with the new sha256")

    sections = ledger_sections((root / LEDGER).read_text(encoding="utf-8"))
    for ap in IDS:
        bodies = sections.get(ap)
        if not bodies:
            problems.append(f"{ap}: no section in the ledger")
            continue
        if len(bodies) > 1:
            problems.append(f"{ap}: more than one section in the ledger")
        body = bodies[0]
        found = re.findall(r"(?m)^- Status:\s*([A-Z_]+)", body)
        if len(found) != 1:
            problems.append(f"{ap}: needs exactly one '- Status:' line (found {len(found)})")
            continue
        status = found[0]
        if status not in STATUSES:
            problems.append(f"{ap}: unknown status {status}")
        if status in ("VERIFIED", "RELEASED"):
            refs = [e.strip().strip(".").lower() for e in re.findall(r"(?i)evidence:\s*([^\n]*)", body)]
            if not any(r not in EMPTY for r in refs):
                problems.append(f"{ap}: {status} without an evidence reference")
            if status == "RELEASED" and not re.search(r"(?mi)^.*(?:→|->)\s*RELEASED\b.*\bdeploy", body):
                problems.append(f"{ap}: RELEASED needs a history line ('... → RELEASED ...') naming the deployment")

    for ap, bodies in sections.items():  # proposed IDs beyond AP-20 must still use valid statuses
        if ap not in IDS:
            problems += [f"{ap}: unknown status {s}" for b in bodies
                         for s in re.findall(r"(?m)^- Status:\s*([A-Z_]+)", b) if s not in STATUSES]
    return problems


def main() -> int:
    problems = check()
    if problems:
        print("Ledger check failed:")
        print("\n".join(f"  - {p}" for p in problems))
        return 1
    print(f"Ledger check passed: {len(IDS)} requirement IDs present with valid statuses.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
