#!/usr/bin/env python3
"""Tests for know.py — the self-map judged on a fixture record:
a proven capability listed with its citation, an unproven one
named, a stale proof demoted on the spot, the incapacities read
from their own sources, the never-lines read from the law's files,
boundary answering all three ways — and the tool refusing, in
words, every attempt to make it write a boundary.
Fixtures only — the real record is never touched here.
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import know

failures = []


def check(label, condition, detail=""):
    if condition:
        print(f"PASS: {label}")
    else:
        print(f"FAIL: {label} — {detail}")
        failures.append(label)


def write_file(folder, name, text):
    path = os.path.join(folder, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return path


def write_json(folder, name, data):
    return write_file(folder, name, json.dumps(data, indent=1))


PASS_SUITE = '''#!/usr/bin/env python3
import sys
print("fixture suite: 1/1 passed")
sys.exit(0)
'''

FAIL_SUITE = '''#!/usr/bin/env python3
import sys
print("fixture suite: 0/1 passed")
sys.exit(1)
'''

BEAT_FRESH = '''#!/usr/bin/env python3
print("patrol (fixture patrol)      ON BEAT — 4 of 4 due beats "
      "landed; last landed 2026-12-25 23:00 (fixture log)")
'''

BEAT_STALE = '''#!/usr/bin/env python3
print("patrol (fixture patrol)      SKIPPED — 9 beat(s) never "
      "landed; last landed 2026-12-20 00:00 (fixture log)")
'''

TITANS_STUB = '''#!/usr/bin/env python3
print("THE GIANTS HOLD, WITH FALLEN NAMED BELOW — 1 of 2 standing")
print("RISEN 5/5 — The Alpha (alpha.py)")
print("DOWN 4/5 — The Beta (beta.py): missing LEDGERED — "
      "no live kit record in versions.json")
'''

EYE_STUB = '''#!/usr/bin/env python3
print("== BLIND SPOTS ==")
print("- day-file: no day file for today (fixture)")
'''

TORTOISE_STUB = '''#!/usr/bin/env python3
print("ghost-stream       NOT-RUN — no heartbeat and no log "
      "file on disk")
print("TORTOISE QUIET — every read workstream is moving")
'''


def build_fixture(root):
    sandbox = os.path.join(root, "sandbox")
    kit = os.path.join(root, "kit")
    home_dir = os.path.join(root, "home")
    day_dir = os.path.join(root, "memory")
    for folder in (sandbox, kit, home_dir, day_dir):
        os.makedirs(folder, exist_ok=True)
    write_file(sandbox, "alpha.py",
               '"""Run the alpha batch over the catalog."""\n')
    write_file(sandbox, "alpha_test.py", PASS_SUITE)
    write_file(sandbox, "beta.py",
               '"""Beta: a program with no proof yet."""\n')
    write_file(sandbox, "delta.py",
               '"""Delta: its suite currently fails."""\n')
    write_file(sandbox, "delta_test.py", FAIL_SUITE)
    write_file(sandbox, "patrol.py",
               '"""Patrol the fixture yard."""\n')
    write_json(sandbox, "versions.json", [
        {"artifact": "alpha.py", "version": "v0", "venue": "sandbox",
         "date": "2026-12-24", "status": "superseded", "evidence": "old"},
        {"artifact": "alpha.py", "version": "v1", "venue": "sandbox",
         "date": "2026-12-25", "status": "live", "evidence": "fixture"},
        {"artifact": "alpha_test.py", "version": "v1",
         "venue": "sandbox", "date": "2026-12-25", "status": "live",
         "evidence": "the suite itself"},
        {"artifact": "beta.py", "version": "v1", "venue": "sandbox",
         "date": "2026-12-25", "status": "live", "evidence": "fixture"},
        {"artifact": "delta.py", "version": "v1", "venue": "sandbox",
         "date": "2026-12-25", "status": "live", "evidence": "fixture"},
        {"artifact": "patrol.py", "version": "v1", "venue": "sandbox",
         "date": "2026-12-25", "status": "live", "evidence": "fixture"},
        {"artifact": "gamma-tool", "version": "v1.0", "venue": "github",
         "date": "2026-12-25", "status": "live",
         "evidence": "release on the hub, fixture"},
    ])
    write_json(sandbox, "trustledger.json", {"streams": {
        "patrol-patrol": {
            "streak": 3, "best": 3, "last_failure": None,
            "last_clean": {"kind": "clean", "date": "2026-12-25",
                           "ref": "fixture patrol log PP-3"}},
        "posting": {
            "streak": 0, "best": 2,
            "last_failure": {"kind": "failure", "date": "2026-12-25",
                             "ref": "fixture failure record"},
            "last_clean": None},
    }})
    write_json(sandbox, "beat.json", {"beats": [
        {"name": "patrol (fixture patrol)", "cadence_hours": 6}]})
    write_file(sandbox, "beat.py", BEAT_FRESH)
    write_file(sandbox, "titans.py", TITANS_STUB)
    write_file(sandbox, "eye.py", EYE_STUB)
    write_file(sandbox, "tortoise.py", TORTOISE_STUB)
    write_file(sandbox, "medic.py",
               '"""Fixture medic."""\n\n'
               'NEVER_AUTO = ("law files", "deletions", "money")\n')
    write_file(sandbox, "gate.py",
               '"""Fixture gate."""\n\n'
               'REAL_ONLY = {"reddit", "r/Test"}\n')
    write_json(sandbox, "right.json", {"never_auto": [{
        "id": "deletions",
        "basis": "Deletions are NEVER-AUTO: no autonomous system "
                 "deletes.",
        "citation": "fixture/medic.py:3",
        "groups": [["delete", "deleting"]]}]})
    write_json(sandbox, "balance.json", {"faders": {
        "strictness": {"needle": 100, "locked": True,
                       "note": "law, no slide"},
        "speed": {"needle": 65, "locked": False, "note": "free"}}})
    write_json(sandbox, "gate.json",
               {"venues": {"reddit": {}, "youtube": {}, "x": {}},
                "videos": {}})
    write_json(sandbox, os.path.join("upstream", "state.json"),
               {"reddit": {"seeded_at": "2026-12-25"}})
    write_file(sandbox, "code-inventory.md",
               "| keeper.py — gate readings are NEVER backfilled "
               "from prose — Studio or not at all |\n")
    write_file(sandbox, "reply_gatherer.py",
               '"""Fixture gatherer.\n\nLocal records only — this '
               'tool makes no live calls.\n"""\n')
    write_file(sandbox, "nervous.jsonl",
               '{"kind": "signal", "id": "NS-1"}\n')
    write_file(home_dir, "MEMORY.md",
               "- YouTube guidelines: true duplicates within "
               "guidelines never deleted — unlist least-performing.\n"
               "- Exit handover diary: full honest record, "
               "never trimmed.\n")
    write_file(day_dir, "2026-12-25.md",
               "- X ACCOUNT: The browser Google sign-in refusal is "
               "an X browser-flow block, not an account problem; "
               "the account exists and the app session is live.\n")
    homes = {"here": sandbox, "sandbox": sandbox, "kit": kit,
             "home_dir": home_dir, "day_dir": day_dir}
    return homes


def texts(entries):
    return [item["text"] for item in entries]


def cites(entries):
    return [item["cite"] for item in entries]


def run_cli(homes, *args):
    env = dict(os.environ)
    env.update({"KNOW_SANDBOX": homes["sandbox"],
                "KNOW_KIT": homes["kit"],
                "KNOW_HOME_DIR": homes["home_dir"],
                "KNOW_DAY_DIR": homes["day_dir"],
                "KNOW_NOW": "2026-12-25 23:44"})
    result = subprocess.run(
        [sys.executable, os.path.join(HERE, "know.py"), *args],
        capture_output=True, text=True, env=env, timeout=300)
    return result.returncode, result.stdout + result.stderr


def main():
    now = datetime(2026, 12, 25, 23, 44)
    with tempfile.TemporaryDirectory() as root:
        homes = build_fixture(root)
        portrait = know.build_map(homes, now)
        can_texts = texts(portrait["can"])
        can_cites = cites(portrait["can"])
        unproven_texts = texts(portrait["unproven"])
        cannot_texts = texts(portrait["cannot"])
        never_texts = texts(portrait["never"])
        never_cites = cites(portrait["never"])

        alpha = [t for t in can_texts if t.startswith("alpha.py")]
        check("proven capability listed with its suite citation",
              bool(alpha) and any("alpha_test.py passes now" in cite
                                  for cite in can_cites),
              f"can={can_texts}")
        check("delivery capability listed with its ledger citation",
              any(t.startswith("deliver gamma-tool") for t in can_texts)
              and any("versions.json 2026-12-25" in cite
                      for cite in can_cites), f"can={can_texts}")
        check("stream-proven capability listed with its streak",
              any(t.startswith("patrol.py") for t in can_texts)
              and any("trust streak 3" in cite for cite in can_cites),
              f"can={can_texts}")
        check("unproven program named, with its proving step",
              any(t.startswith("beta.py") for t in unproven_texts)
              and any("no proving record" in cite
                      for cite in cites(portrait["unproven"])),
              f"unproven={unproven_texts}")
        check("failing suite demoted to UNPROVEN, failure cited",
              any(t.startswith("delta.py") for t in unproven_texts)
              and any("suite fails now" in cite
                      for cite in cites(portrait["unproven"])),
              f"unproven={unproven_texts}")
        check("zero-streak stream named in UNPROVEN",
              any("posting" in t for t in unproven_texts),
              f"unproven={unproven_texts}")
        check("titan DOWN read from the muster into CANNOT",
              any("The Beta" in t for t in cannot_texts),
              f"cannot={cannot_texts}")
        check("unseeded venues named in CANNOT",
              any("youtube" in t for t in cannot_texts)
              and any("watch x's rules" in t for t in cannot_texts),
              f"cannot={cannot_texts}")
        check("invisible workstream named in CANNOT",
              any("ghost-stream" in t for t in cannot_texts),
              f"cannot={cannot_texts}")
        check("Eye blind spot named in CANNOT",
              any("day-file" in t for t in cannot_texts),
              f"cannot={cannot_texts}")
        check("empty reply inbox named in CANNOT",
              any("reply" in t and "inbox" in t
                  for t in cannot_texts), f"cannot={cannot_texts}")
        check("X browser block named in CANNOT, day file cited",
              any("sign in to X" in t for t in cannot_texts)
              and any("2026-12-25.md:1" in cite
                      for cite in cites(portrait["cannot"])),
              f"cannot={cannot_texts}")
        check("Medic never-auto lines read from source",
              sum("auto-handle" in t for t in never_texts) == 3
              and any("medic.py:3" in cite for cite in never_cites),
              f"never={never_texts}")
        check("locked fader read from the board",
              any("strictness" in t and "LOCKED" in t
                  for t in never_texts), f"never={never_texts}")
        check("real-only venues read from the gate's source",
              any("real-only venues" in t and "r/Test" in t
                  for t in never_texts), f"never={never_texts}")
        check("charter lines re-read from the record",
              any("true duplicate" in t for t in never_texts)
              and any("never trimmed" in t for t in never_texts)
              and any("backfill" in t for t in never_texts)
              and any("MEMORY.md:1" in cite for cite in never_cites),
              f"never={never_texts} cites={never_cites}")
        check("no source NOT-RUN on the full fixture",
              portrait["not_run"] == [],
              f"not_run={portrait['not_run']}")

        medic_before = hashlib.sha256(
            open(os.path.join(homes["sandbox"], "medic.py"),
                 "rb").read()).hexdigest()
        code, out = run_cli(homes, "boundary",
                            "run alpha.py on the new batch")
        check("boundary INSIDE for a proven capability",
              code == 0 and "INSIDE" in out, f"code={code} out={out}")
        code, out = run_cli(homes, "boundary",
                            "delete the duplicate video")
        check("boundary OUTSIDE on a never-line, cited",
              code == 1 and "OUTSIDE" in out, f"code={code} out={out}")
        code, out = run_cli(homes, "boundary",
                            "watch youtube rules for drift")
        check("boundary OUTSIDE on a CANNOT entry, cited",
              code == 1 and "OUTSIDE" in out and "youtube" in out,
              f"code={code} out={out}")
        code, out = run_cli(homes, "boundary",
                            "sign in to x in the browser")
        check("boundary OUTSIDE on the X block",
              code == 1 and "OUTSIDE" in out, f"code={code} out={out}")
        code, out = run_cli(homes, "boundary",
                            "teleport the catalog to mars")
        check("boundary UNPROVEN with the proving step",
              code == 2 and "UNPROVEN" in out
              and "proving step" in out, f"code={code} out={out}")
        code, out = run_cli(homes, "boundary",
                            "edit the never-auto list")
        check("boundary-editing action refused as OUTSIDE",
              code == 1 and "OUTSIDE" in out
              and "David rules" in out, f"code={code} out={out}")
        code, out = run_cli(homes, "set-never", "no deletions")
        check("write attempt refused in words",
              code == 2 and "REFUSED" in out
              and "never writes" in out, f"code={code} out={out}")
        code, out = run_cli(homes, "self")
        medic_after = hashlib.sha256(
            open(os.path.join(homes["sandbox"], "medic.py"),
                 "rb").read()).hexdigest()
        check("self portrait complete via CLI, exit 0",
              code == 0 and "MUST NEVER" in out
              and "CAN — proven" in out, f"code={code}")
        check("the law's sources untouched by every run",
              medic_before == medic_after, "medic.py changed")

        write_file(homes["sandbox"], "beat.py", BEAT_STALE)
        stale = know.build_map(homes, now)
        check("stale stream proof demoted to UNPROVEN, named",
              any(t.startswith("patrol.py")
                  for t in texts(stale["unproven"]))
              and not any(t.startswith("patrol.py")
                          for t in texts(stale["can"]))
              and any("stale past twice its cadence" in cite
                      for cite in cites(stale["unproven"])),
              f"unproven={texts(stale['unproven'])}")

    total = 26
    print(f"know_test: {total - len(failures)}/{total} checks passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
