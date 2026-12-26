#!/usr/bin/env python3
"""THE CONDUCTOR (built 2026-12-25, from the polymath connections) —
reads the Mixer board and sets the effective mix for a kind of job.
The board holds David's standing balance; a job class may pull a fader
toward caution (posting, uploading, paying) but may NEVER loosen a
locked fader or push past the board toward risk. Every conducting is
logged on the board, so the daily sync can learn which mixes earned.
Run: conductor.py <post|build|research|upload|social|voice>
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
                           "mix": effective})
    with open(BOARD_FILE, "w", encoding="utf-8") as handle:
        json.dump(board, handle, indent=1)
    return effective

def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    board = load_board()
    effective = conduct(board, sys.argv[1])
    if effective is None:
        print(f"NOT-RUN: no job class named {sys.argv[1]}")
        return 2
    print(f"mix for {sys.argv[1]}:")
    for name, needle in effective.items():
        fader = board["faders"][name]
        lock = " LOCKED" if fader["locked"] else ""
        print(f"  {name}: {fader['left']} [{needle}] {fader['right']}{lock}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
