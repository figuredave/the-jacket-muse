#!/usr/bin/env python3
"""THE CONDUCTOR (built 2026-12-25, from the polymath connections) —
reads the Mixer board and sets the effective mix for a kind of job.
The board holds David's standing balance; a job class may pull a fader
toward caution (posting, uploading, paying) but may NEVER loosen a
locked fader or push past the board toward risk. Every conducting is
logged on the board, so the daily sync can learn which mixes earned.

PREDICTION LINE (research upgrade, PDSA — Deming's Study step needs a
prediction to study against): every conducted job logs a one-line
PREDICTION of its expected outcome beside the mix. The daily sync
compares prediction vs outcome; a mismatch is a finding, recorded to
the day file — without a prediction a pass can only confirm, never
surprise.

ERROR BUDGETS (research upgrade, SRE): the board carries audit_budget
and fix_budget faders (STANDARD tier). `conductor.py overflow <n>`
answers for a day with n diagnostic findings: within the fix budget,
work flows; beyond it, the excess is OVERFLOW — new non-essential
work freezes and the overflow is reported, never silently queued.

Run: conductor.py <post|build|research|upload|social|voice>
     conductor.py overflow <findings-count>
"""
import json, sys, datetime, os

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD_FILE = os.path.join(HERE, "balance.json")

# Job classes: fader -> ceiling (max needle) or floor (min needle).
# Only caution-ward limits live here; freedom comes from the board.
JOB_LIMITS = {
    "post":     {"speed": ("max", 40), "crew": ("max", 50)},
    "upload":   {"speed": ("max", 40), "crew": ("max", 50)},
    "build":    {"speed": ("min", 60)},
    "research": {"voice": ("max", 10), "autonomy": ("min", 70)},
    "social":   {"speed": ("max", 50)},
    "voice":    {"autonomy": ("max", 30)},
}

# One falsifiable line per job class, written BEFORE the job runs.
# The daily sync scores the day against these — prediction vs outcome.
PREDICTIONS = {
    "post": "the gate passes it or stops it; nothing posts unverified",
    "upload": "the upload lands and processing reaches PROCESSED",
    "build": "the build's own tests pass on the first full run",
    "research": "the findings cite sources a checker can reopen",
    "social": "the post lands inside the pace and margin lines",
    "voice": "the take waits for David's ear before anything ships",
}

def load_board():
    with open(BOARD_FILE, encoding="utf-8") as handle:
        return json.load(handle)

def conduct(board, job):
    if job not in JOB_LIMITS:
        return None
    effective = {}
    for name, fader in board["faders"].items():
        needle = fader["needle"]
        limit = JOB_LIMITS[job].get(name)
        if limit and not fader["locked"]:
            kind, value = limit
            needle = min(needle, value) if kind == "max" else max(needle, value)
        effective[name] = needle
    stamp = datetime.datetime.now().isoformat(timespec="seconds")
    board["moves"].append({"at": stamp, "conducted": job,
                           "mix": effective,
                           "prediction": PREDICTIONS[job]})
    with open(BOARD_FILE, "w", encoding="utf-8") as handle:
        json.dump(board, handle, indent=1)
    return effective


def findings_verdict(board, count):
    """The error-budget answer for a day's diagnostic findings: the
    fix_budget needle is the day's fix capacity. Returns None when the
    board carries no fix_budget fader (NOT-RUN, never a guess)."""
    fader = board["faders"].get("fix_budget")
    if fader is None:
        return None
    budget = fader["needle"]
    return {"findings": count, "budget": budget,
            "overflow": max(0, count - budget),
            "frozen": count > budget}


def report_overflow(board, count):
    verdict = findings_verdict(board, count)
    if verdict is None:
        print("NOT-RUN: the board carries no fix_budget fader")
        return 2
    stamp = datetime.datetime.now().isoformat(timespec="seconds")
    board["moves"].append({"at": stamp, "overflow_check": verdict})
    with open(BOARD_FILE, "w", encoding="utf-8") as handle:
        json.dump(board, handle, indent=1)
    if not verdict["frozen"]:
        print(f"findings {count} within fix budget {verdict['budget']} "
              f"— no freeze")
        return 0
    print(f"OVERFLOW: findings {count} exceed fix budget "
          f"{verdict['budget']} by {verdict['overflow']} — new "
          f"non-essential work FREEZES; the overflow is reported, "
          f"not silently queued")
    return 1


def main():
    board = load_board()
    if len(sys.argv) == 3 and sys.argv[1] == "overflow":
        return report_overflow(board, int(sys.argv[2]))
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    effective = conduct(board, sys.argv[1])
    if effective is None:
        print(f"NOT-RUN: no job class named {sys.argv[1]}")
        return 2
    print(f"mix for {sys.argv[1]}:")
    for name, needle in effective.items():
        fader = board["faders"][name]
        lock = " LOCKED" if fader["locked"] else ""
        print(f"  {name}: {fader['left']} [{needle}] {fader['right']}{lock}")
    print(f"  prediction: {PREDICTIONS[sys.argv[1]]}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
