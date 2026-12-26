#!/usr/bin/env python3
"""RISE OF THE TITANS (David, 2026-12-25) — the muster of the giants.

The load-bearing instruments of this system — the ones everything
else hangs on — standing up together, each verified upright on the
same five marks. A titan that cannot prove every mark is DOWN, with
the missing mark named. No titan rises on a claim.

THE FIVE MARKS OF STANDING (each read at source, never from a
summary):
  1. BUILT    — the program is on disk in the sandbox and compiles.
  2. TESTED   — its own suite passes NOW (the muster runs it).
  3. READABLE — the readability checker reads it CLEAN.
  4. LEDGERED — a live record in the Version Ledger for BOTH the
                sandbox and the kit venue (latest record decides).
  5. SEALED   — its kit edition is inside the current kit zip.

THE LAW: the muster is a reading, not a repair crew — it names the
fallen; fixing them belongs to their own crews under Fix Yourself.
And a titan DOWN on TESTED blocks the word "operational" for the
whole body in the verdict line — the giants hold the roof; one down
is reported at the top, not buried.

THE ROLL (titans.json, beside this file) is earned, not
aspirational: a candidate whose build is not on record — no program
on disk — is REFUSED from the roll at load, named with its reason.
In-flight builds join when their completion lands.

Usage:
  titans.py muster   walk the roll, every titan judged on five marks
  titans.py rise     the summary count alone: n of N standing
Exit codes: 0 = every titan risen, 1 = at least one down,
2 = NOT-RUN (the roll or the ledger could not be read).
Homes can be overridden for tests: TITANS_SANDBOX, TITANS_KIT,
TITANS_ROLL.
"""
import json
import os
import py_compile
import subprocess
import sys
import tempfile
import zipfile

MARKS = ("BUILT", "TESTED", "READABLE", "LEDGERED", "SEALED")
SUITE_TIMEOUT = 300


def default_homes():
    """Where the body's parts live, derived from this file's home."""
    here = os.path.dirname(os.path.abspath(__file__))
    if os.path.basename(here) == "sandbox":
        workspace = os.path.dirname(here)
    elif os.path.basename(os.path.dirname(here)) == "your_files":
        workspace = os.path.dirname(os.path.dirname(os.path.dirname(here)))
    else:
        workspace = os.path.dirname(here)
    sandbox = os.environ.get(
        "TITANS_SANDBOX", os.path.join(workspace, "sandbox"))
    kit = os.environ.get(
        "TITANS_KIT", os.path.join(workspace, "your_files", "the-jacket"))
    roll = os.environ.get(
        "TITANS_ROLL", os.path.join(here, "titans.json"))
    return {"here": here, "sandbox": sandbox, "kit": kit, "roll": roll}


def load_json_list(path):
    """A JSON list read from disk; None when unreadable or not a list."""
    if not os.path.isfile(path):
        return None
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return None
    return data if isinstance(data, list) else None


def load_roll(homes):
    """The roll as written; None when it cannot be read at all."""
    return load_json_list(homes["roll"])


def validate_roll(entries, homes):
    """Split the roll into the standing roll and the refused.

    A candidate with no program on disk in the sandbox has no build
    on record — it is refused by name, never quietly carried.
    """
    accepted = []
    refused = []
    for entry in entries:
        program = entry.get("program", "")
        path = os.path.join(homes["sandbox"], program)
        if program and os.path.isfile(path):
            accepted.append(entry)
        else:
            refused.append({
                "name": entry.get("name", program or "?"),
                "reason": f"no build on record — {program} is not on "
                          f"disk in the sandbox",
            })
    return accepted, refused


def mark_built(entry, homes):
    path = os.path.join(homes["sandbox"], entry["program"])
    if not os.path.isfile(path):
        return False, "program not on disk in the sandbox"
    try:
        with tempfile.TemporaryDirectory() as scratch:
            target = os.path.join(scratch, "compiled.pyc")
            py_compile.compile(path, cfile=target, doraise=True)
    except py_compile.PyCompileError as error:
        return False, f"does not compile: {error.msg.strip()}"
    return True, "on disk, compiles"


def mark_tested(entry, homes):
    program = entry["program"]
    suite = program[:-3] + "_test.py" if program.endswith(".py") else None
    if not suite:
        return False, "program name carries no suite convention"
    suite_path = os.path.join(homes["sandbox"], suite)
    if not os.path.isfile(suite_path):
        return False, f"no suite on record ({suite} absent)"
    try:
        result = subprocess.run(
            [sys.executable, suite_path],
            cwd=homes["sandbox"], capture_output=True, text=True,
            timeout=SUITE_TIMEOUT)
    except subprocess.TimeoutExpired:
        return False, f"suite exceeded {SUITE_TIMEOUT}s without finishing"
    except OSError as error:
        return False, f"suite could not be run: {error}"
    if result.returncode != 0:
        tail = (result.stdout + result.stderr).strip().splitlines()
        detail = tail[-1] if tail else "no output"
        return False, f"suite fails now: {detail[:120]}"
    return True, f"{suite} passes now"


def mark_readable(entry, homes):
    checker = None
    for home in (homes["sandbox"], homes["kit"], homes["here"]):
        candidate = os.path.join(home, "readability.py")
        if os.path.isfile(candidate):
            checker = candidate
            break
    if checker is None:
        return False, "readability checker not found in either home"
    program_path = os.path.join(homes["sandbox"], entry["program"])
    try:
        result = subprocess.run(
            [sys.executable, checker, program_path],
            capture_output=True, text=True, timeout=120)
    except (subprocess.TimeoutExpired, OSError) as error:
        return False, f"readability check could not run: {error}"
    if result.returncode != 0:
        return False, "readability gaps on record"
    return True, "readability CLEAN"


def load_ledger(homes):
    return load_json_list(os.path.join(homes["sandbox"], "versions.json"))


def latest_live_venues(records, artifact):
    """Venues where the artifact's LATEST record reads live.

    The ledger is append-only history; the newest record for an
    artifact on a venue is the one that speaks for it.
    """
    latest = {}
    for record in records:
        if record.get("artifact") == artifact:
            latest[record.get("venue")] = record.get("status")
    return {venue for venue, status in latest.items() if status == "live"}


def mark_ledgered(entry, homes, records):
    if records is None:
        return False, "Version Ledger unreadable — no reading taken"
    live = latest_live_venues(records, entry["program"])
    missing = [venue for venue in ("sandbox", "kit") if venue not in live]
    if missing:
        named = " and ".join(missing)
        return False, f"no live {named} record in versions.json"
    return True, "live records on sandbox and kit"


def mark_sealed(entry, homes):
    zip_path = os.path.join(homes["kit"], "the-jacket.zip")
    if not os.path.isfile(zip_path):
        return False, "kit zip not found — nothing is sealed"
    kit_name = entry.get("kit_name", entry["program"])
    try:
        with zipfile.ZipFile(zip_path) as archive:
            names = set(archive.namelist())
    except (OSError, zipfile.BadZipFile):
        return False, "kit zip unreadable — seal unproven"
    if kit_name not in names:
        return False, f"{kit_name} is not inside the current kit zip"
    return True, f"{kit_name} sealed in the kit zip"


def judge_titan(entry, homes, records):
    checks = {
        "BUILT": mark_built(entry, homes),
        "TESTED": mark_tested(entry, homes),
        "READABLE": mark_readable(entry, homes),
        "LEDGERED": mark_ledgered(entry, homes, records),
        "SEALED": mark_sealed(entry, homes),
    }
    missing = [
        {"mark": mark, "reason": checks[mark][1]}
        for mark in MARKS if not checks[mark][0]
    ]
    return {
        "name": entry["name"],
        "program": entry["program"],
        "risen": not missing,
        "missing": missing,
        "marks_held": len(MARKS) - len(missing),
    }


def verdict_line(judged):
    standing = sum(1 for titan in judged if titan["risen"])
    tested_down = [
        titan["name"] for titan in judged
        if any(gap["mark"] == "TESTED" for gap in titan["missing"])
    ]
    if tested_down:
        head = ("THE BODY IS NOT OPERATIONAL — down on TESTED: "
                + ", ".join(tested_down))
    elif standing == len(judged):
        head = "ALL TITANS STAND — the body is operational"
    else:
        head = "THE GIANTS HOLD, WITH FALLEN NAMED BELOW"
    return f"{head} — {standing} of {len(judged)} standing", standing


def run_muster(homes, full=True):
    entries = load_roll(homes)
    if entries is None:
        print("NOT-RUN: the roll (titans.json) could not be read")
        return 2
    records = load_ledger(homes)
    accepted, refused = validate_roll(entries, homes)
    judged = [judge_titan(entry, homes, records) for entry in accepted]
    line, standing = verdict_line(judged)
    print(line)
    if full:
        for titan in judged:
            if titan["risen"]:
                print(f"RISEN 5/5 — {titan['name']} ({titan['program']})")
            else:
                gaps = "; ".join(
                    f"{gap['mark']} — {gap['reason']}"
                    for gap in titan["missing"])
                print(f"DOWN {titan['marks_held']}/5 — {titan['name']} "
                      f"({titan['program']}): missing {gaps}")
        for refusal in refused:
            print(f"REFUSED FROM THE ROLL — {refusal['name']}: "
                  f"{refusal['reason']}")
    return 0 if standing == len(judged) and judged else 1


def main():
    homes = default_homes()
    if len(sys.argv) < 2:
        print("NOT-RUN: usage — titans.py muster | rise")
        return 2
    command = sys.argv[1]
    if command == "muster":
        return run_muster(homes, full=True)
    if command == "rise":
        return run_muster(homes, full=False)
    print(f"NOT-RUN: unknown command {command!r} — muster | rise")
    return 2


if __name__ == "__main__":
    sys.exit(main())
