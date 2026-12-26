#!/usr/bin/env python3
"""PACECHECK — the sharing calendar, checked from the posted
record (David's rules: topics/socials-and-sharing.md SHARING —
LATERAL, NOT LINEAR, clarified 2026-12-21; MEMORY.md social
pace). The Rabbit already barks at one video reposted inside
3 days and at 3+ consecutive posting days for a single video.
What nothing checked is the FIGURE-level calendar the lateral
law actually governs, read from gate.json's posted records:

  - SAME-DAY STACK: one figure (video name) posted more than
    once on the same calendar day, across any venues — the
    figure fronts everything that day
  - BACK-TO-BACK: one figure posted on two consecutive posting
    days — no space away from the same stuff
  - VENUE BLAST: one venue receiving posts on 3+ consecutive
    calendar days — the standing pace is every other day

  pacecheck.py scan     the whole posted record, flags printed
  pacecheck.py figure "<name>"   one figure's posting days

Exit: 0 = clean, 1 = flags found, 2 = NOT-RUN / usage.
Registry: gate.json beside this file (env GATE_FILE overrides).
A video with no posted records is invisible here — the checker
reads the record that exists, never invents one.
"""
import json, os, sys
from datetime import date, timedelta

REGISTRY = os.environ.get(
    "GATE_FILE",
    os.path.join(os.path.dirname(os.path.abspath(__file__)),
                 "gate.json"))


def load_gate():
    if not os.path.isfile(REGISTRY):
        return None
    with open(REGISTRY, encoding="utf-8") as handle:
        return json.load(handle)


def collect(gate):
    figure_days = {}
    venue_days = {}
    for video in gate.get("videos", {}).values():
        name = video.get("name") or "?"
        for post in video.get("posted", []):
            day = post.get("date")
            venue = post.get("venue")
            if not day:
                continue
            figure_days.setdefault(name, []).append((day, venue))
            if venue:
                venue_days.setdefault(venue, set()).add(day)
    return figure_days, venue_days


def consecutive_runs(days):
    runs = []
    ordered = sorted(set(days))
    start = 0
    for index in range(1, len(ordered) + 1):
        if (index == len(ordered) or
                date.fromisoformat(ordered[index]) -
                date.fromisoformat(ordered[index - 1]) !=
                timedelta(days=1)):
            if index - start >= 2:
                runs.append((ordered[start], ordered[index - 1],
                             index - start))
            start = index
    return runs


def scan(gate):
    figure_days, venue_days = collect(gate)
    flags = []
    for name, posts in sorted(figure_days.items()):
        by_day = {}
        for day, venue in posts:
            by_day.setdefault(day, []).append(venue)
        for day, venues in sorted(by_day.items()):
            if len(venues) > 1:
                flags.append(
                    f"SAME-DAY STACK: {name} posted {len(venues)}x "
                    f"on {day} ({', '.join(sorted(v for v in venues if v))})")
        for first, last, length in consecutive_runs(by_day.keys()):
            flags.append(
                f"BACK-TO-BACK: {name} posted on {length} "
                f"consecutive days ({first} → {last}) — give the "
                "figure space")
    for venue, days in sorted(venue_days.items()):
        for first, last, length in consecutive_runs(days):
            if length >= 3:
                flags.append(
                    f"VENUE BLAST: {venue} received posts on "
                    f"{length} consecutive days ({first} → {last}) "
                    "— the standing pace is every other day")
    return flags


def main(argv):
    gate = load_gate()
    if gate is None:
        print("NOT-RUN: gate.json missing or unreadable")
        return 2
    if not argv or argv[0] == "scan":
        flags = scan(gate)
        if flags:
            print(f"PACECHECK — {len(flags)} flag(s):")
            for flag in flags:
                print(f"  {flag}")
            return 1
        print("PACECHECK — clean: no figure stacks, no back-to-back "
              "figures, no venue blasts in the posted record")
        return 0
    if argv[0] == "figure" and len(argv) == 2:
        figure_days, _ = collect(gate)
        posts = figure_days.get(argv[1])
        if not posts:
            print(f"NOT-RUN: no posted records for {argv[1]}")
            return 2
        for day, venue in sorted(posts):
            print(f"  {day}  {venue}")
        return 0
    print("NOT-RUN: usage — scan|figure \"<name>\"")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
