#!/usr/bin/env python3
"""Tests for resuscitate.py — a miniature city in a temp dir:
a sound superseded tool, a broken tool, a tool killed by a later
precedent, and a missing path. All runs are subprocess calls to the
real CLI with RESUSCITATE_ROOT pointed at the miniature.
Run: python3 resuscitate_test.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = []


def check(label, condition, detail=""):
    RESULTS.append((label, bool(condition)))
    print(("PASS " if condition else "FAIL ") + label
          + ((" — " + detail) if detail and not condition else ""))


def write_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(content)


def run_cli(root, arguments):
    env = dict(os.environ, RESUSCITATE_ROOT=root)
    sandbox = os.path.join(root, "workspace", "sandbox")
    proc = subprocess.run(
        [sys.executable, os.path.join(sandbox, "resuscitate.py")]
        + arguments,
        capture_output=True, text=True, env=env, timeout=120)
    return proc.returncode, proc.stdout + proc.stderr


SOUNDTOOL = (
    '"""SOUNDTOOL — rings a bell when a check passes.\n\n'
    'Prints the tone word. Kept from the early bench days.\n"""\n'
    'TONE = "ding"\n\n\n'
    'def main():\n'
    '    print(TONE)\n\n\n'
    'if __name__ == "__main__":\n'
    '    main()\n')

SOUNDTOOL_TEST = (
    "import soundtool\n"
    "assert soundtool.TONE == 'ding'\n"
    "print('soundtool test ok')\n")

BROKENTOOL = (
    '"""BROKENTOOL — counts the crates on the dock.\n\n'
    'Reads its counter and reports the number.\n"""\n'
    'VALUE = 1\n\n\n'
    'def main():\n'
    '    print(VALUE)\n\n\n'
    'if __name__ == "__main__":\n'
    '    main()\n')

BROKENTOOL_TEST = (
    "import brokentool\n"
    "assert brokentool.VALUE == 2, 'counter drifted'\n"
    "print('brokentool test ok')\n")

SUNBEAM = (
    '"""SUNBEAM — auto posting of sunbeam greetings to every venue.\n\n'
    'Sends a greeting card to each venue on the list.\n"""\n\n\n'
    'def main():\n'
    '    print("hello venues")\n\n\n'
    'if __name__ == "__main__":\n'
    '    main()\n')

LANTERN = (
    '"""LANTERN — lights the workbench corner.\n\n'
    'Prints its glow word. Retired when the bench was rewired.\n"""\n'
    'GLOW = "amber"\n\n\n'
    'def main():\n'
    '    print(GLOW)\n\n\n'
    'if __name__ == "__main__":\n'
    '    main()\n')

LANTERN_TEST = (
    "import lantern\n"
    "assert lantern.GLOW == 'amber'\n"
    "print('lantern test ok')\n")


def build_city(root):
    sandbox = os.path.join(root, "workspace", "sandbox")
    os.makedirs(sandbox, exist_ok=True)
    for helper in ("resuscitate.py", "versions.py", "chainlog.py",
                   "readability.py"):
        shutil.copy2(os.path.join(HERE, helper),
                     os.path.join(sandbox, helper))
    write_file(os.path.join(root, "MEMORY.md"),
               "# Memory\nStanding notes. The kettle is on the stove.\n")
    write_file(os.path.join(root, "workspace", "exit-handover.md"),
               "# Diary\nEntries live here.\n")
    write_file(os.path.join(root, "memory", "2026-12-10.md"),
               "# 2026-12-10\nQuiet day. Worked on the garden fence.\n")
    write_file(os.path.join(root, "memory", "2026-12-20.md"),
               "# 2026-12-20\nRuling recorded: sunbeam auto posting is "
               "banned — never auto-post a sunbeam greeting.\n")
    write_file(os.path.join(sandbox, "patterns.md"),
               "# Patterns\nSteady hands, plain words.\n")
    ledger = [
        {"artifact": "soundtool", "version": "v1", "venue": "sandbox",
         "date": "2026-12-05", "status": "superseded",
         "evidence": "replaced by soundtool v2 in the runner pack"},
        {"artifact": "soundtool", "version": "v2", "venue": "runner",
         "date": "2026-12-05", "status": "live",
         "evidence": "runner pack listing read at the source"},
    ]
    write_file(os.path.join(sandbox, "versions.json"),
               json.dumps(ledger, indent=1))
    graveyard = os.path.join(sandbox, "graveyard")
    write_file(os.path.join(graveyard, "soundtool.py"), SOUNDTOOL)
    write_file(os.path.join(graveyard, "soundtool_test.py"),
               SOUNDTOOL_TEST)
    write_file(os.path.join(graveyard, "brokentool.py"), BROKENTOOL)
    write_file(os.path.join(graveyard, "brokentool_test.py"),
               BROKENTOOL_TEST)
    write_file(os.path.join(graveyard, "lantern.py"), LANTERN)
    write_file(os.path.join(graveyard, "lantern_test.py"), LANTERN_TEST)
    sunbeam_path = os.path.join(graveyard, "sunbeam.py")
    write_file(sunbeam_path, SUNBEAM)
    old_stamp = time.mktime((2026, 12, 1, 12, 0, 0, 0, 0, -1))
    os.utime(sunbeam_path, (old_stamp, old_stamp))
    write_file(os.path.join(sandbox, "quarantine", "oldthing.py"),
               '"""OLDTHING — a leftover widget."""\nprint("old")\n')
    return sandbox, graveyard


def main():
    root = tempfile.mkdtemp(prefix="resuscitate-city-")
    try:
        sandbox, graveyard = build_city(root)
        soundtool = os.path.join(graveyard, "soundtool.py")
        code, out = run_cli(root, ["attempt", soundtool])
        check("superseded-but-sound tool is REVIVED", code == 0
              and "RULING: REVIVED" in out, out[-300:])
        check("revived copy promoted to the live home",
              os.path.isfile(os.path.join(sandbox, "soundtool.py")))
        check("ruling records BOTH standards (death-date and today)",
              "death-date standard (its own era test): PASS" in out
              and "death-date standard PASS" in out
              and "today's standard PASS" in out, out[-500:])
        entries = json.loads(open(os.path.join(
            sandbox, "versions.json"), encoding="utf-8").read())
        check("revival recorded in the version ledger",
              any(entry.get("artifact") == "soundtool"
                  and entry.get("version", "").startswith("revived-")
                  for entry in entries))
        lantern = os.path.join(graveyard, "lantern.py")
        code, out = run_cli(root, ["attempt", lantern, "--museum"])
        check("sound tool can be ruled MUSEUM instead of revived",
              code == 0 and "RULING: MUSEUM" in out
              and "NOT production" in out, out[-400:])
        check("museum copy lands in the museum home, not production",
              os.path.isfile(os.path.join(sandbox, "resuscitate-museum",
                                          "lantern.py"))
              and not os.path.isfile(os.path.join(sandbox, "lantern.py")))
        entries = json.loads(open(os.path.join(
            sandbox, "versions.json"), encoding="utf-8").read())
        check("museum status recorded distinctly in the ledger",
              any(entry.get("artifact") == "lantern"
                  and entry.get("status") == "museum"
                  and entry.get("version", "").startswith("museum-")
                  for entry in entries))
        check("ruling written to the resuscitate log",
              os.path.isfile(os.path.join(sandbox,
                                          "resuscitate-log.jsonl")))
        brokentool = os.path.join(graveyard, "brokentool.py")
        code, out = run_cli(root, ["attempt", brokentool])
        check("broken tool STAYS DEAD with the failure as reason",
              code == 1 and "STAYS DEAD" in out
              and "test fails" in out, out[-300:])
        code, out = run_cli(root, ["attempt", brokentool])
        check("second attempt on a ruled-dead artifact is REFUSED",
              code == 1 and "REFUSED" in out, out[-300:])
        code, out = run_cli(root, ["attempt", brokentool,
                                   "--reconsider",
                                   "upstream claims the counter was fixed"])
        check("reconsider with new evidence is heard (not refused)",
              "REFUSED" not in out and "RECONSIDERED" in out,
              out[-300:])
        sunbeam = os.path.join(graveyard, "sunbeam.py")
        code, out = run_cli(root, ["examine", sunbeam])
        check("examine names abandonment and finds the drift",
              code == 0 and "abandoned" in out
              and "PRECEDENT DRIFT: 1" in out, out[-400:])
        code, out = run_cli(root, ["attempt", sunbeam])
        check("drift-killed tool STAYS DEAD with the citation",
              code == 1 and "STAYS DEAD" in out
              and "2026-12-20" in out, out[-300:])
        code, out = run_cli(root, ["examine",
                                   os.path.join(graveyard, "ghost.py")])
        check("unreadable source answers NOT-RUN",
              code == 2 and "NOT-RUN" in out, out[-200:])
        code, out = run_cli(root, ["ward"])
        check("ward lists the graveyard candidates",
              code == 0 and "oldthing" in out, out[-200:])
    finally:
        shutil.rmtree(root, ignore_errors=True)
    failed = [label for label, passed in RESULTS if not passed]
    print(str(len(RESULTS) - len(failed)) + "/" + str(len(RESULTS))
          + " passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
