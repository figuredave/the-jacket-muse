#!/usr/bin/env python3
"""Tests for hurricane.py — fixture caches, stub instruments.

Each fixture home is a miniature body: a hurricane.json registry,
live asset files, backups where the scenario gives them, a copy of
the real chainlog.py (the chained-log asset's own checker), and —
for the allclear scenarios — stub Spine/Titans/Tranquility programs
standing exactly where the real instruments stand, since
hurricane's contract is composing those instruments at their
source. The live files' bytes are compared before and after every
drill: a drill that touches the live file fails the suite.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HURRICANE = os.path.join(HERE, "hurricane.py")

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
    env = dict(os.environ, HURRICANE_HOME=home)
    done = subprocess.run([sys.executable, HURRICANE, *arguments],
                          capture_output=True, text=True, env=env)
    return done.returncode, done.stdout + done.stderr


def write(path, text):
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def read_bytes(path):
    with open(path, "rb") as handle:
        return handle.read()


def base_home():
    home = tempfile.mkdtemp(prefix="hurricane-fixture-")
    shutil.copy2(os.path.join(HERE, "chainlog.py"),
                 os.path.join(home, "chainlog.py"))
    write(os.path.join(home, "reg.json"), '{"gate": "live"}\n')
    write(os.path.join(home, "reg.backup"), '{"gate": "last-good"}\n')
    write(os.path.join(home, "lost.json"), '{"ledger": "live"}\n')
    sys.path.insert(0, home)
    import chainlog
    log_path = os.path.join(home, "log.jsonl")
    chainlog.append_entry(log_path, "first entry")
    chainlog.append_entry(log_path, "second entry")
    registry = {"assets": [
        {"name": "reg.json", "path": "reg.json", "kind": "json",
         "backup": {"location": "reg.backup", "method": "fixture copy"},
         "backup_verified": "2026-12-25T00:00:00-05:00",
         "restore": ["copy reg.backup over reg.json", "re-read it"],
         "verify": "json parse", "rehearsed": False},
        {"name": "lost.json", "path": "lost.json", "kind": "json",
         "backup": None, "backup_verified": None,
         "restore": ["no backup on record"], "verify": "json parse",
         "rehearsed": False},
        {"name": "log", "path": ".", "kind": "chained-log",
         "members": ["log.jsonl"], "backup": None,
         "backup_verified": None,
         "restore": ["restore the member, verify its chain"],
         "verify": "chainlog verify", "rehearsed": False},
    ], "debts": []}
    write(os.path.join(home, "hurricane.json"), json.dumps(registry))
    return home


def stub(home, program, body):
    write(os.path.join(home, program), body)


SPINE_OK = "import sys\nsys.exit(0)\n"
TRANQ_WEIGHT = "print('TRANQUILITY: WEIGHT')\n"
TITANS_DOWN = ("print('DOWN 3/5 — Fake (fake.py): missing "
               "TESTED — no suite on record')\n"
               "import sys\nsys.exit(1)\n")
TITANS_UP = "print('RISEN 5/5 — Fake (fake.py)')\n"


def test_supplies_and_gaps():
    home = base_home()
    code, output = run(home, "supplies")
    check("supplies exits 1 while gaps stand", code == 1)
    check("gap flagged, named, before the asset table",
          "GAP: lost.json" in output
          and output.index("GAP: lost.json") < output.index("ASSETS:"))
    check("backed asset is no gap, marked UNREHEARSED in words",
          "GAP: reg.json" not in output and "UNREHEARSED" in output)
    check("chained-log asset with no backup is a gap too",
          "GAP: log —" in output)
    shutil.rmtree(home, ignore_errors=True)


def test_drill_rehearses_without_touching_live():
    home = base_home()
    live = os.path.join(home, "reg.json")
    before = read_bytes(live)
    code, output = run(home, "drill", "reg.json")
    check("drill on a backed asset passes", code == 0
          and "DRILL PASS" in output)
    check("the live file is byte-identical after the drill",
          read_bytes(live) == before)
    code, output = run(home, "supplies")
    check("the passed drill clears the UNREHEARSED mark",
          "reg.json: live=present" in output
          and "restore=REHEARSED" in output)
    code, output = run(home, "drill", "lost.json")
    check("drill on a gap asset FAILs and says the gap is the finding",
          code == 1 and "cannot rehearse" in output)
    shutil.rmtree(home, ignore_errors=True)


def test_stock_then_drill_a_chained_log():
    home = base_home()
    live = os.path.join(home, "log.jsonl")
    before = read_bytes(live)
    code, output = run(home, "stock", "log")
    check("stock pre-positions a snapshot backup", code == 0
          and "STOCKED" in output)
    code, output = run(home, "drill", "log")
    check("drill restores the chained log in scratch and its own "
          "checker verifies the chain", code == 0
          and "DRILL PASS" in output)
    check("the live log is byte-identical after the drill",
          read_bytes(live) == before)
    shutil.rmtree(home, ignore_errors=True)


def allclear_home(titans_body):
    home = base_home()
    stub(home, "spine.py", SPINE_OK)
    stub(home, "tranquility.py", TRANQ_WEIGHT)
    stub(home, "titans.py", titans_body)
    return home


def test_allclear_refuses_a_down_titan():
    home = allclear_home(TITANS_DOWN)
    code, output = run(home, "allclear")
    check("allclear refuses while a titan is down on TESTED",
          code == 1 and "NOT CLEAR" in output and "TESTED" in output)
    shutil.rmtree(home, ignore_errors=True)


def test_allclear_with_debts_carried():
    home = allclear_home(TITANS_UP)
    code, output = run(home, "allclear")
    check("allclear refuses on uncarried relief gaps",
          code == 1 and "named debt" in output)
    code, _output = run(home, "carry", "lost.json", "no source exists")
    check("carry records the gap as a named debt", code == 0)
    code, _output = run(home, "carry", "log", "originals, no second copy")
    check("the chained-log gap can be carried too", code == 0)
    code, output = run(home, "carry", "lost.json", "again")
    check("a debt is never carried twice", code == 1
          and "ALREADY CARRIED" in output)
    code, output = run(home, "allclear")
    check("allclear declares ALL CLEAR once gaps are closed or "
          "carried and the instruments stand", code == 0
          and "ALL CLEAR" in output)
    shutil.rmtree(home, ignore_errors=True)


def test_stock_then_drill_a_single_file():
    home = base_home()
    live = os.path.join(home, "lost.json")
    before = read_bytes(live)
    code, output = run(home, "stock", "lost.json")
    check("stock pre-positions a single-file snapshot", code == 0
          and "STOCKED" in output)
    snapshot = os.path.join(home, "hurricane-cache", "lost.json")
    check("the snapshot is the file at its registered location",
          os.path.isfile(snapshot) and read_bytes(snapshot) == before)
    code, output = run(home, "drill", "lost.json")
    check("drill rehearses the single-file restore and passes",
          code == 0 and "DRILL PASS" in output)
    check("the live file is byte-identical after stock and drill",
          read_bytes(live) == before)
    shutil.rmtree(home, ignore_errors=True)


def test_stock_and_drill_a_directory_asset():
    home = base_home()
    docs = os.path.join(home, "docs")
    os.makedirs(os.path.join(docs, "topics"))
    write(os.path.join(docs, "2026-12-25.md"), "the day itself\n")
    write(os.path.join(docs, "topics", "note.md"), "a nested page\n")
    registry = json.loads(read_bytes(
        os.path.join(home, "hurricane.json")).decode("utf-8"))
    registry["assets"].append(
        {"name": "docs", "path": "docs", "kind": "text",
         "directory": True, "backup": None, "backup_verified": None,
         "restore": ["copy the snapshot back over docs"],
         "verify": "present and non-empty", "rehearsed": False})
    write(os.path.join(home, "hurricane.json"), json.dumps(registry))
    code, output = run(home, "stock", "docs")
    check("stock snapshots a directory asset whole", code == 0
          and "STOCKED: docs — 2 file(s)" in output)
    code, output = run(home, "drill", "docs")
    check("drill restores the directory, nested members included",
          code == 0 and "DRILL PASS" in output
          and "topics/note.md" in output.replace(os.sep, "/"))
    check("the live directory is untouched by the drill",
          read_bytes(os.path.join(docs, "2026-12-25.md"))
          == b"the day itself\n")
    shutil.rmtree(home, ignore_errors=True)


def test_bare_folder_is_not_run():
    home = tempfile.mkdtemp(prefix="hurricane-bare-")
    code, output = run(home, "supplies")
    check("a home with no registry answers NOT-RUN, never a "
          "guessed all-supplied", code == 2 and "NOT-RUN" in output)
    shutil.rmtree(home, ignore_errors=True)


def main():
    test_supplies_and_gaps()
    test_drill_rehearses_without_touching_live()
    test_stock_then_drill_a_chained_log()
    test_stock_then_drill_a_single_file()
    test_stock_and_drill_a_directory_asset()
    test_allclear_refuses_a_down_titan()
    test_allclear_with_debts_carried()
    test_bare_folder_is_not_run()
    print(f"{CHECKS - len(FAILURES)}/{CHECKS} checks passed")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
