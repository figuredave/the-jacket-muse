#!/usr/bin/env python3
"""Tests for repairman.py — fixture homes, stub citizens.

The stubs stand exactly where the real programs stand and speak
their real output shapes: keeper-fixes.md and the report are files,
puzzle/titans/beat are printers, virus prints its JSON scan, and the
titans stub is behavioural — it reads the fixture versions.json and
flags the Gatekeeper's LEDGERED mark only while no live kit record
stands, so the verify-or-reopen loop is genuinely exercised.
"""
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import repairman  # noqa: E402

CHECKS = 0
FAILURES = []


def check(label, condition):
    global CHECKS
    CHECKS += 1
    if condition:
        print("PASS: " + label)
    else:
        FAILURES.append(label)
        print("FAIL: " + label)


def write(home, filename, text):
    with open(os.path.join(home, filename), "w") as handle:
        handle.write(text)


KEEPER = """# Keeper fix queue

- [CREW] conflicting records for widget.py v1 on kit: statuses ['live', 'superseded'] — the stale record must be corrected by its citizen (sandbox/versions.json)
- [DAVID] double-live breakdown-video on youtube: ['v1', 'v2'] — one must be unlisted or superseded by ruling (sandbox/versions.json)
- [UNRECOVERABLE-BY-PROSE] 91 gate records lack a reading (e.g. yjjJSxx4uqI) — readings come from Studio, never from prose (sandbox/gate.json)
- [CORRECTION] Keeper sweep 1 misapplied one trust recovery; the false entry was removed and the fix recorded here.
"""

VIRUS_STUB = """import json
report = {"infections": [
  {"id": "double-live:breakdown-video@youtube",
   "signature": "double-live", "subject": "breakdown-video@youtube",
   "detail": "2 versions stand live at once: v1, v2"},
  {"id": "kit-ahead-edition:widget.py",
   "signature": "kit-ahead-edition", "subject": "widget.py",
   "detail": "the kit copy is newer than its original"},
  {"id": "sourceless-reading:gate VID00000001",
   "signature": "sourceless-reading", "subject": "gate VID00000001",
   "detail": "one reading without the other"}],
  "not_run": []}
print(json.dumps(report))
"""

TITANS_STUB = """import json, os
ledger_path = os.path.join(os.getcwd(), "versions.json")
rows = []
if os.path.exists(ledger_path):
    with open(ledger_path) as handle:
        rows = json.load(handle)
live = [row for row in rows if row.get("artifact") == "gate.py"
        and row.get("venue") == "kit" and row.get("status") == "live"]
if live:
    print("RISEN 5/5 — The Gatekeeper (gate.py)")
else:
    print("DOWN 4/5 — The Gatekeeper (gate.py): missing LEDGERED — "
          "no live kit record in versions.json")
"""

VERSIONS_GOOD = """import json, os, sys
path = os.path.join(os.getcwd(), "versions.json")
rows = json.load(open(path)) if os.path.exists(path) else []
if sys.argv[1] == "add":
    rows.append({"artifact": sys.argv[2], "version": sys.argv[3],
                 "venue": sys.argv[4], "status": sys.argv[5],
                 "evidence": " ".join(sys.argv[6:])})
    json.dump(rows, open(path, "w"))
    print("recorded")
"""

VERSIONS_BROKEN = """import json, os, sys
target = os.path.join(os.getcwd(), "versions.json")
try:
    rows = json.load(open(target))
except OSError:
    rows = []
record = {"artifact": sys.argv[2], "version": sys.argv[3],
          "venue": "sandbox", "status": sys.argv[5],
          "evidence": "written to the wrong venue"}
rows.append(record)
with open(target, "w") as handle:
    json.dump(rows, handle)
print("recorded")
"""

PUZZLE_STUB = """print("THE PICTURE — 3 of 5 pieces placed; 1 unplaced; 1 misplaced")
print("UNPLACED sandbox:orphan.json — an open question, not a resting state")
print("MISPLACED sandbox:wrong.py — spine.json hangs it on vault, but its code connections run only to readings")
print("PICTURE: CONTRADICTED")
"""

BEAT_STUB = """print("dog (watchdog patrol)      SKIPPED — 2 beat(s) never landed (first 2026-12-24 11:19)")
print("owl                        ON BEAT — 12 of 12 due beats landed")
print("BEAT BOOK — 1 on beat, 2 skipped beat(s)")
"""

MEDIC_STATE = {
    "held": {"patrol": {"incident": "dog_barks:2026-12-25",
                        "reason": "dog barked — a human must rule on it"}},
    "incidents": {"dog_barks:2026-12-25": {
        "status": "escalated",
        "reading": "dog barked today — a posting problem a human "
                   "must rule on"}},
    "repair_locks": {}, "baselines": {}}

REPORT = """# PROJECT SANDBOX — estate sweep + repair report

## sandbox — 3 programs

### FAILING-CODE (1)
- **pot.py**
  - suite pot_test.py: 7/9 pot tests passed

## Failing data (estate registries)

- **versions.json — Version Ledger flags** — {'flags': ["DOUBLE-LIVE breakdown-video on youtube: ['v1', 'v2']"]} — outcome: OWED

## Stuck (fix attempted, not healed)

## Owed (owner named)

- Version Ledger flag: DOUBLE-LIVE breakdown-video on youtube: ['v1', 'v2'] — owner: David — resolving the flag is a platform action
"""

FORWARD_PLAN = {"dispositions": [
    {"disposition": "HELD-PREPARED", "kind": "work", "class": "ADVANCE",
     "source": "rebuild-queue",
     "move": "Rebuild the cover for 'Widget' — owed thumbnail work"}],
    "blocked": []}


def fixture_home(versions_stub=VERSIONS_GOOD, extra_keeper=""):
    home = tempfile.mkdtemp(prefix="repairman-fixture-")
    write(home, "keeper-fixes.md", KEEPER + extra_keeper)
    write(home, "virus.py", VIRUS_STUB)
    write(home, "titans.py", TITANS_STUB)
    write(home, "versions.py", versions_stub)
    write(home, "versions.json", "[]")
    write(home, "puzzle.py", PUZZLE_STUB)
    write(home, "beat.py", BEAT_STUB)
    write(home, "medic-state.json", json.dumps(MEDIC_STATE))
    write(home, "project-sandbox-report.md", REPORT)
    record = {"seq": 1, "entry": json.dumps(FORWARD_PLAN)}
    write(home, "forward-runs.jsonl", json.dumps(record) + "\n")
    return home


def gathered(home):
    outcome = repairman.run_gather(home)
    repairs, order = repairman.fold_state(home)
    return outcome, repairs, order


def by_key(repairs, key):
    for repair in repairs.values():
        if repair["key"] == key:
            return repair
    return None


def test_gather_and_dedup():
    home = fixture_home()
    outcome, repairs, _order = gathered(home)
    check("gather completes on the fixture estate", outcome == 0)
    ok, _message = repairman.verify_book(home)
    check("the book's chain verifies", ok)
    entry = by_key(repairs, "double-live|breakdown-video|youtube")
    check("the double-live repair is ONE entry", entry is not None)
    sources = {cite["source"] for cite in entry["citations"]}
    check("named three ways, one entry: keeper + virus + "
          "project-sandbox all cite it",
          {"keeper", "virus", "project-sandbox"} <= sources)
    check("the merged entry carries the most restrictive class "
          "(JUDGMENT)", entry["cls"] == "JUDGMENT")
    medic = by_key(repairs, "medic-escalation|dog_barks:2026-12-25")
    check("the medic escalation and the held stream are one entry",
          medic is not None and len(medic["citations"]) == 2)
    shutil.rmtree(home)


def test_work_closes_and_never_touches_judgment():
    home = fixture_home()
    gathered(home)
    outcome = repairman.run_work(home, 3)
    repairs, _order = repairman.fold_state(home)
    titan = by_key(repairs, "titan-mark|gate.py|ledgered")
    check("work ran", outcome == 0)
    check("the LEDGERED gap is CLOSED after its fix",
          titan["state"] == "CLOSED")
    check("the closing record cites the verification",
          "titans.py muster" in titan.get("verification", ""))
    judgment = by_key(repairs, "double-live|breakdown-video|youtube")
    check("the JUDGMENT entry was carried, never worked",
          judgment["state"] == "OPEN" and not judgment["attempts"])
    governance = by_key(repairs, "virus|sourceless-reading:gate VID00000001")
    check("the GOVERNANCE entry was carried, never worked",
          governance["state"] == "OPEN" and not governance["attempts"])
    shutil.rmtree(home)


def test_failed_verification_reopens():
    home = fixture_home(versions_stub=VERSIONS_BROKEN)
    gathered(home)
    repairman.run_work(home, 1)
    repairs, _order = repairman.fold_state(home)
    titan = by_key(repairs, "titan-mark|gate.py|ledgered")
    check("a fix the flagger still flags does NOT close the entry",
          titan["state"] == "OPEN")
    check("the failed attempt is appended to the entry",
          len(titan["attempts"]) == 1 and
          "still flags" in titan["attempts"][0]["result"])
    shutil.rmtree(home)


def test_planted_omission_is_caught():
    home = fixture_home(
        extra_keeper="- [WOBBLE] a repair no class can read\n")
    outcome = repairman.run_gather(home)
    check("gather refuses an unaccountable source line", outcome == 1)
    check("the book was NOT written over the gap",
          not os.path.exists(os.path.join(home, "repairs.jsonl")))
    shutil.rmtree(home)


def test_bare_home_is_not_run():
    home = tempfile.mkdtemp(prefix="repairman-bare-")
    outcome = repairman.run_gather(home)
    check("a bare home answers NOT-RUN, never a faked empty book",
          outcome == 2)
    check("no book is written in a bare home",
          not os.path.exists(os.path.join(home, "repairs.jsonl")))
    shutil.rmtree(home)


def main():
    test_gather_and_dedup()
    test_work_closes_and_never_touches_judgment()
    test_failed_verification_reopens()
    test_planted_omission_is_caught()
    test_bare_home_is_not_run()
    print(f"{CHECKS - len(FAILURES)}/{CHECKS} checks passed")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
