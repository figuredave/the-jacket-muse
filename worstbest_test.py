#!/usr/bin/env python3
"""Tests for worstbest.py — fixture libraries in miniature homes.

Each fixture home carries its own worstbest.json (a two-book library
over toy undertakings), the files its verifications point at, and —
for the supply scenario — a miniature hurricane.json. The real
registry is never touched: WORSTBEST_HOME redirects every run.
"""
import json
import os
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
WORSTBEST = os.path.join(HERE, "worstbest.py")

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


def run(home, *arguments):
    env = dict(os.environ, WORSTBEST_HOME=home)
    done = subprocess.run([sys.executable, WORSTBEST, *arguments],
                          capture_output=True, text=True, env=env)
    return done.returncode, done.stdout + done.stderr


def write(path, text):
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def write_json(path, data):
    write(path, json.dumps(data))


def make_zip(path):
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("member.py", "print('ok')\n")


def add_zip(home):
    make_zip(os.path.join(home, "kit.zip"))


def case(case_id, title, **fields):
    built = {"id": case_id, "title": title, "domains": ["toy"],
             "precedent": "a recorded failure, fixture reference"}
    built.update(fields)
    return built


def launch_home(worst_cases=(), best_cases=(), extra=None):
    registry = {"undertakings": [{"name": "launch", "title": "A toy launch",
                                  "domains": ["toy"]}],
                "worst_cases": list(worst_cases),
                "best_cases": list(best_cases), "proposals": []}
    home = tempfile.mkdtemp(prefix="worstbest-test-")
    write_json(os.path.join(home, "worstbest.json"), registry)
    if extra:
        extra(home)
    return home


ZIP_STEP = {"text": "testzip first",
            "verify": {"kind": "zip_ok", "path": "kit.zip"}}
ZIP_WORST = case("bad-zip", "The zip is corrupt when it ships",
                 preparation=ZIP_STEP)
PICKUP_BEST = case("picked-up", "Someone picks the work up and stars it",
                   precedent="a recorded upside, fixture reference",
                   capture={"text": "the watcher reports it",
                            "verify": {"kind": "file", "path": "kit.zip"}})


# --- a fully prepared plan reads READY ---
home = launch_home([ZIP_WORST], [PICKUP_BEST], add_zip)
code, out = run(home, "plan", "launch")
check("ready plan exits 0", code == 0)
check("ready plan verdicts READY", "VERDICT: READY" in out)
check("prepared worst labeled", "[PREPARED]" in out)
check("capturable best labeled", "[CAPTURABLE]" in out)

# --- an unprepared worst makes the plan INCOMPLETE, gap named ---
bare_worst = case("no-prep", "The server is down on launch morning",
                  preparation=None)
code, out = run(launch_home([bare_worst]), "plan", "launch")
check("unprepared worst exits 1", code == 1)
check("verdict INCOMPLETE", "VERDICT: INCOMPLETE" in out)
check("gap named by id", "worst 'no-prep': UNPREPARED" in out)

# --- an imagined worst is kept and labeled IMAGINED ---
meteor = case("meteor", "A meteor hits the datacenter", precedent=None,
              preparation=ZIP_STEP)
code, out = run(launch_home([meteor], extra=add_zip), "plan", "launch")
check("imagined worst labeled IMAGINED", "IMAGINED" in out)
check("imagined but prepared still READY", code == 0)

# --- a best with no capture step is flagged a wish ---
famous = case("famous", "The work becomes famous",
              precedent="a recorded upside, fixture reference", capture=None)
code, out = run(launch_home([], [famous]), "plan", "launch")
check("captureless best exits 1", code == 1)
check("wish flagged by name", "[WISH]" in out and "wishful shape: ABSENT" in out)
check("wish named in the gaps", "best 'famous': WISH" in out)

# --- a phantom preparation fails: the step exists, its check does not ---
phantom = case("phantom", "The backup is gone when it is needed",
               preparation={"text": "restore from the backup",
                            "verify": {"kind": "file", "path": "backup.zip"}})
code, out = run(launch_home([phantom]), "plan", "launch")
check("phantom preparation exits 1", code == 1)
check("phantom labeled PHANTOM", "[PHANTOM]" in out)
check("phantom detail names the missing file", "backup.zip" in out)

# --- a preparation verified against its source: the supply cache ---
SUPPLY_WORST = case(
    "registry-corrupt", "The gate registry corrupts the night before",
    preparation={"text": "restore gate.json from the Hurricane supply",
                 "verify": {"kind": "asset_supply", "path": "hurricane.json",
                            "asset": "gate.json"}})


def supplies_with_backup(location):
    def build(home):
        cache = {"assets": [{"name": "gate.json",
                             "backup": {"location": location,
                                        "method": "fixture"}}]}
        write_json(os.path.join(home, "hurricane.json"), cache)
    return build


def stocked_supplies(home):
    supplies_with_backup("backups/gate.json.last-good")(home)
    os.makedirs(os.path.join(home, "backups"), exist_ok=True)
    write(os.path.join(home, "backups", "gate.json.last-good"), "{}")


home = launch_home([SUPPLY_WORST], extra=stocked_supplies)
code, out = run(home, "plan", "launch")
check("supply-backed preparation stands", code == 0 and "[PREPARED]" in out)
check("supply detail names the backup", "backed up at" in out)

home = launch_home([SUPPLY_WORST], extra=supplies_with_backup("backups/gone.json"))
code, out = run(home, "plan", "launch")
check("missing backup makes the preparation phantom",
      code == 1 and "[PHANTOM]" in out)

# --- an accepted worst counts only with its precedent ---
accepted = case("accepted-risk", "The venue is slow that day and the run lands late",
                accepted=True)
code, out = run(launch_home([accepted]), "plan", "launch")
check("accepted-with-precedent reads ACCEPTED", "[ACCEPTED]" in out and code == 0)

# --- events: a booked worst, a booked best, and an unbooked surprise ---
home = launch_home([ZIP_WORST], [PICKUP_BEST], add_zip)
code, out = run(home, "event", "the zip arrived corrupt at the hub")
check("booked worst exits 0", code == 0 and "PLANNED WORST" in out)
code, out = run(home, "event", "someone picked the work up and starred it")
check("booked best exits 0", code == 0 and "PLANNED BEST" in out)
code, out = run(home, "event", "a flood in the building took the power out")
check("unbooked event exits 1", code == 1 and "UNBOOKED" in out)
saved = json.load(open(os.path.join(home, "worstbest.json"), encoding="utf-8"))
check("unbooked event proposed its own entry",
      len(saved["proposals"]) == 1
      and "itself" in saved["proposals"][0]["precedent"])
log_lines = open(os.path.join(home, "worstbest-log.jsonl"),
                 encoding="utf-8").readlines()
check("every event reached the log", len(log_lines) == 3)

# --- the ledger check reads newest-record standing, not any-live-ever ---
LEDGER_WORST = case(
    "two-live", "Two versions stand live on the venue at once",
    preparation={"text": "supersede the old version in the same pass",
                 "verify": {"kind": "ledger_single_live", "path": "versions.json",
                            "artifact": "kit", "venue": "github"}})


def ledger_with(records):
    def build(home):
        write_json(os.path.join(home, "versions.json"), records)
    return build


closed_history = [{"artifact": "kit", "version": "v1", "venue": "github",
                   "status": "live"},
                  {"artifact": "kit", "version": "v1", "venue": "github",
                   "status": "superseded"},
                  {"artifact": "kit", "version": "v2", "venue": "github",
                   "status": "live"}]
home = launch_home([LEDGER_WORST], extra=ledger_with(closed_history))
code, out = run(home, "plan", "launch")
check("a closed live record does not double-count", code == 0 and "[PREPARED]" in out)
check("single live named", "exactly one live kit on github: v2" in out)

standing_double = [{"artifact": "kit", "version": "v1", "venue": "github",
                    "status": "live"},
                   {"artifact": "kit", "version": "v2", "venue": "github",
                    "status": "live"}]
home = launch_home([LEDGER_WORST], extra=ledger_with(standing_double))
code, out = run(home, "plan", "launch")
check("two standing live versions fail the check",
      code == 1 and "2 live versions" in out)

# --- a bare folder answers NOT-RUN ---
bare = tempfile.mkdtemp(prefix="worstbest-bare-")
code, out = run(bare, "plan", "launch")
check("bare folder is NOT-RUN", code == 2 and "NOT-RUN" in out)

print(f"\n{CHECKS - len(FAILURES)}/{CHECKS} checks passed")
if FAILURES:
    print("FAILURES:", "; ".join(FAILURES))
    sys.exit(1)
