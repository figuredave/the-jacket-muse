#!/usr/bin/env python3
"""THE CODIFICATION CENSUS — MAKE EVERYTHING CODE (David's capstone
order, 2026-12-25 23:55). Everything in this system that exists only
as WORDS — a rule in MEMORY.md, a pattern in patterns.md, a line in
the rules checklist, a standing practice — must become runnable CODE
that enforces or checks it, until the prose is the documentation OF
the code, not a substitute for it. What is inherently David's
judgment stays words, named as such: that residue is the
un-codeable core, and naming it honestly is part of the deliverable.

This citizen keeps the census. codify.json holds one entry per
standing rule: its citation, its status, and — for CODED — the
program and the specific check inside that program that enforces
it. The census does not trust its own registry: a rule counted
CODED needs the enforcing code LOCATED (the cited marker must be
found in the cited file's source), never a program with a similar
name. Wishful Thinking's standard applies to the census itself —
a marker that is not found demotes the entry in the printed
coverage and exits 1, so a stale registry cannot read clean.

Statuses:
  coded    a named program enforces or checks the rule; the check
           is cited as a marker string in that program's source.
  partial  a program touches the rule but the check is incomplete;
           the gap is stated on the entry.
  words    nothing runnable stands behind the rule. Every words
           entry carries WHY it stays words: judgment (David's
           taste/ruling/ear — a program must not decide it),
           external (the check lives in a place no sandbox program
           can read — a platform surface, a browser session), or
           not-yet-designed (mechanical in principle; nobody has
           designed the checker yet).

Usage:
  codify.py census [home] [--list]   verify + print coverage
  codify.py list <coded|partial|words> [home]
  codify.py show <entry-id> [home]
Exit codes: census 0 = registry honest, 1 = demotions (a coded or
partial claim failed verification), 2 = NOT-RUN / usage.
The registry lives beside this file (codify.json); a missing or
unreadable registry answers NOT-RUN, never an invented coverage.
"""
import json, os, sys

STATUSES = ("coded", "partial", "words")
WHY_KINDS = ("judgment", "external", "not-yet-designed")


def home_dir(argv):
    for arg in argv:
        if not arg.startswith("--") and arg not in ("census", "list",
                                                    "show"):
            if os.path.isdir(arg):
                return arg
    return os.path.dirname(os.path.abspath(__file__))


def load_registry(home):
    path = os.path.join(home, "codify.json")
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def marker_found(home, entry):
    target = entry.get("check_file") or entry.get("program")
    if not target or not entry.get("check"):
        return False, "no check cited"
    path = os.path.join(home, target)
    if not os.path.isfile(path):
        return False, f"cited file {target} not on disk"
    with open(path, encoding="utf-8", errors="replace") as handle:
        return entry["check"] in handle.read(), target


def effective_status(home, entry):
    """The status the evidence supports, which may demote the claim."""
    declared = entry["status"]
    if declared == "coded":
        found, note = marker_found(home, entry)
        if found:
            return "coded", ""
        return "partial", f"DEMOTED: check not located ({note})"
    if declared == "partial" and entry.get("program"):
        path = os.path.join(home, entry["program"])
        if not os.path.isfile(path):
            return "words", f"DEMOTED: cited program {entry['program']} missing"
    return declared, ""


def run_census(home, registry, show_list):
    counts = {status: 0 for status in STATUSES}
    demotions = []
    rows = []
    for entry in registry["entries"]:
        status, note = effective_status(home, entry)
        counts[status] += 1
        rows.append((entry, status, note))
        if note:
            demotions.append((entry["id"], note))
    total = sum(counts.values())
    print(f"CODIFICATION CENSUS — {total} standing rules on record")
    for status in STATUSES:
        print(f"  {status:8s} {counts[status]}")
    coded_share = counts["coded"] * 100 // total if total else 0
    print(f"  coverage: {coded_share}% coded")
    for entry_id, note in demotions:
        print(f"  !! {entry_id}: {note}")
    if show_list:
        for entry, status, note in rows:
            print(f"  [{status}] {entry['id']} — {entry['rule']}")
    return 1 if demotions else 0


def run_list(home, registry, wanted):
    for entry in registry["entries"]:
        status, note = effective_status(home, entry)
        if status != wanted:
            continue
        line = f"{entry['id']} — {entry['rule']} [{entry['source']}]"
        if status == "coded":
            line += f" :: {entry['program']} :: {entry['check']!r}"
        elif status == "partial":
            line += f" :: GAP: {entry.get('gap', '')}"
        else:
            line += f" :: WHY WORDS: {entry.get('why', '')}"
        if note:
            line += f" ({note})"
        print(line)
    return 0


def run_show(home, registry, entry_id):
    for entry in registry["entries"]:
        if entry["id"] == entry_id:
            print(json.dumps(entry, indent=2))
            status, note = effective_status(home, entry)
            print(f"effective status: {status} {note}")
            return 0
    print(f"NOT-RUN: no entry {entry_id}")
    return 2


def main(argv):
    args = [arg for arg in argv if not arg.startswith("--")]
    home = home_dir(argv)
    registry = load_registry(home)
    if registry is None:
        print("NOT-RUN: codify.json missing or unreadable")
        return 2
    if not args or args[0] == "census":
        return run_census(home, registry, "--list" in argv)
    if args[0] == "list" and len(args) >= 2 and args[1] in STATUSES:
        return run_list(home, registry, args[1])
    if args[0] == "show" and len(args) >= 2:
        return run_show(home, registry, args[1])
    print("NOT-RUN: usage — census|list <status>|show <id> [home]")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
