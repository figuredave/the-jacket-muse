#!/usr/bin/env python3
"""THE MIXER (David, 2026-12-25) — perimeters set as spectrums, not switches.
Each perimeter is a fader between two poles with a needle position 0-100
(0 = full left pole, 100 = full right pole, 50 = center where both hold).
Muse rides the balance to run smooth, like a DJ rides a mix. Moves are
logged append-only. LOCKED faders are taped down by David's non-negotiable
laws — set refuses them.
Confidence tiers (Find 13) live in the sidecar tiers.json — LAW for the
locked faders, STANDARD for faders David has ruled numbers for, PRACTICE
for the rest — and show prints each fader's tier beside it. The sidecar
grades binding force only; it never moves a needle or a lock.
Run: balance.py show | set <name> <0-100> | log
"""
import json, sys, datetime, os

BOARD_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "balance.json")
TIERS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "tiers.json")

def load_board():
    with open(BOARD_FILE, encoding="utf-8") as handle:
        return json.load(handle)

def load_tiers():
    if not os.path.exists(TIERS_FILE):
        return {}
    with open(TIERS_FILE, encoding="utf-8") as handle:
        return json.load(handle)

def save_board(board):
    with open(BOARD_FILE, "w", encoding="utf-8") as handle:
        json.dump(board, handle, indent=1)

def show(board, tiers):
    for name, fader in board["faders"].items():
        lock = " LOCKED" if fader["locked"] else ""
        tier = tiers.get(name, "UNMARKED")
        print(f"{name} [{tier}]: {fader['left']} [{fader['needle']}] "
              f"{fader['right']}{lock} — {fader['note']}")

def set_needle(board, name, value):
    fader = board["faders"].get(name)
    if fader is None:
        return f"NOT-RUN: no fader named {name}"
    if fader["locked"]:
        return f"HELD: {name} is locked by law at {fader['needle']} — {fader['note']}"
    if not 0 <= value <= 100:
        return "NOT-RUN: needle must be 0-100"
    old = fader["needle"]
    fader["needle"] = value
    stamp = datetime.datetime.now().isoformat(timespec="seconds")
    board["moves"].append({"at": stamp, "fader": name,
                           "from": old, "to": value})
    save_board(board)
    return f"{name}: {old} -> {value} ({fader['left']} .. {fader['right']})"

def main():
    board = load_board()
    arguments = sys.argv[1:]
    if not arguments or arguments[0] == "show":
        show(board, load_tiers())
        return 0
    if arguments[0] == "set" and len(arguments) == 3:
        print(set_needle(board, arguments[1], int(arguments[2])))
        return 0
    if arguments[0] == "log":
        for move in board["moves"][-10:]:
            print(move)
        return 0
    print(__doc__)
    return 2

if __name__ == "__main__":
    sys.exit(main())
