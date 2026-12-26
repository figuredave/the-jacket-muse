#!/usr/bin/env python3
"""Tests for FRESHNESS — no old scripts (patterns.md:133). Pair
checks settle CURRENT / SUPERSEDED / UNPROVEN from bytes and mtimes,
never from confidence; the ledger settles what pairs cannot; the
audit attests the Updater's own survey instead of re-measuring it.
Runs against scratch estates; the real kit and ledger are untouched.
Run: python3 freshness_test.py — prints N/N passed, exit 0 if all.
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


def write(path, text):
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def run_tool(folder, env_extra, *arguments):
    env = dict(os.environ)
    env.update(env_extra)
    proc = subprocess.run(
        [sys.executable, os.path.join(folder, "freshness.py")]
        + list(arguments), capture_output=True, text=True, timeout=120,
        env=env, cwd=folder)
    return proc.returncode, proc.stdout + proc.stderr


def main():
    with tempfile.TemporaryDirectory() as folder:
        for name in ("freshness.py", "updater.py"):
            shutil.copy2(os.path.join(HERE, name),
                         os.path.join(folder, name))
        old_copy = os.path.join(folder, "old.py")
        new_copy = os.path.join(folder, "new.py")
        write(old_copy, "print('version one')\n")
        time.sleep(0.05)
        write(new_copy, "print('version two')\n")
        env = {"FRESHNESS_REGISTRY": os.path.join(folder, "none.json")}
        code, out = run_tool(folder, env, "check", old_copy,
                             "--against", new_copy)
        check("an older differing copy is SUPERSEDED, by name cited",
              code == 1 and "SUPERSEDED" in out
              and "new.py" in out, out[-300:])
        code, out = run_tool(folder, env, "check", new_copy,
                             "--against", old_copy)
        check("the newer copy of the pair is CURRENT",
              code == 0 and "CURRENT" in out, out[-300:])
        twin = os.path.join(folder, "twin.py")
        shutil.copy2(new_copy, twin)
        code, out = run_tool(folder, env, "check", new_copy,
                             "--against", twin)
        check("byte-identical copies are CURRENT",
              code == 0 and "byte-identical" in out, out[-300:])
        ledger = os.path.join(folder, "versions.json")
        entries = [
            {"artifact": "widget.py", "version": "v2", "venue": "kit",
             "date": "2026-12-26", "status": "live",
             "evidence": "applied by the gauntlet"},
            {"artifact": "gadget.py", "version": "v1", "venue": "kit",
             "date": "2026-12-25", "status": "superseded",
             "evidence": "superseded by v2"}]
        write(ledger, json.dumps(entries))
        env = {"FRESHNESS_REGISTRY": ledger}
        code, out = run_tool(folder, env, "check", "widget.py")
        check("a live ledger entry settles CURRENT with its citation",
              code == 0 and "CURRENT" in out and "v2" in out,
              out[-300:])
        code, out = run_tool(folder, env, "check", "gadget.py")
        check("a superseded-only ledger record settles SUPERSEDED",
              code == 1 and "SUPERSEDED" in out
              and "superseded by v2" in out, out[-300:])
        code, out = run_tool(folder, env, "check", "mystery.py")
        check("no ledger entry is UNPROVEN, never a guess",
              code == 2 and "UNPROVEN" in out, out[-300:])
        sandbox = os.path.join(folder, "estate-sandbox")
        kit = os.path.join(folder, "estate-kit")
        os.makedirs(sandbox)
        os.makedirs(kit)
        write(os.path.join(sandbox, "alpha.py"), "print('new')\n")
        write(os.path.join(kit, "alpha.py"), "print('old')\n")
        write(os.path.join(sandbox, "beta.py"), "print('same')\n")
        write(os.path.join(kit, "beta.py"), "print('same')\n")
        os.utime(os.path.join(kit, "alpha.py"),
                 (1000000000, 1000000000))
        audit_env = {"UPDATER_SANDBOX": sandbox, "UPDATER_KIT": kit,
                     "UPDATER_LEDGER": ledger}
        code, out = run_tool(folder, audit_env, "audit")
        check("audit attests the Updater survey: kit-behind reads "
              "SUPERSEDED, identical reads CURRENT",
              code == 0 and "alpha.py: SUPERSEDED" in out
              and "beta.py: CURRENT" in out
              and "wraps and attests" in out, out[-400:])
        check("audit names the weekly-cadence DRAFT, creates nothing",
              "freshness-beatbook-draft.md" in out
              and "no cron created" in out, out[-300:])
    failed = [label for label, passed in RESULTS if not passed]
    print(str(len(RESULTS) - len(failed)) + "/" + str(len(RESULTS))
          + " passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
