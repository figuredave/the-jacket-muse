#!/usr/bin/env python3
"""Tests for acedia.py — with a stalled registry the response writes
dispatch records for the stalled stream's standing routine work; with
a fresh registry it exits quiet and writes nothing. Uses tortoise.py's
own env overrides (STALL_REGISTRY / STALL_LOG_DIR / STALL_NOW)."""
import json
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.join(HERE, "acedia.py")
RESULTS = []


def case(name, ok, detail=""):
    RESULTS.append((name, ok))
    print(("PASS " if ok else "FAIL ") + name +
          ((" — " + detail) if detail and not ok else ""))


def make_env(scratch, log_age_old):
    env = dict(os.environ)
    registry = {"patrols": {"dog": "every 6h"}, "heartbeats": {}}
    reg_path = os.path.join(scratch, "schedule-registry.json")
    with open(reg_path, "w", encoding="utf-8") as handle:
        json.dump(registry, handle)
    log_path = os.path.join(scratch, "dog-patrol-log.md")
    with open(log_path, "w", encoding="utf-8") as handle:
        handle.write("patrol log\n")
    if log_age_old:
        old = time.time() - 40 * 3600
        os.utime(log_path, (old, old))
    env["STALL_REGISTRY"] = reg_path
    env["STALL_LOG_DIR"] = scratch
    env["STALL_NOW"] = "2026-12-26 12:00"
    env["ACEDIA_LOG"] = os.path.join(scratch, "acedia-log.jsonl")
    reg_file = os.path.join(scratch, "acedia.json")
    with open(reg_file, "w", encoding="utf-8") as handle:
        json.dump({"dog": ["queue continuation: next sweep"]}, handle)
    env["ACEDIA_REGISTRY"] = reg_file
    return env


def main():
    stall_dir = tempfile.mkdtemp(prefix="acedia-stall-")
    env = make_env(stall_dir, True)
    proc = subprocess.run([sys.executable, TARGET, "check"],
                          capture_output=True, text=True, env=env)
    logged = ""
    if os.path.isfile(env["ACEDIA_LOG"]):
        logged = open(env["ACEDIA_LOG"], encoding="utf-8").read()
    case("stall dispatches routine work",
         proc.returncode == 0 and "DISPATCHED dog" in proc.stdout,
         proc.stdout + proc.stderr)
    record = json.loads(logged.strip().splitlines()[-1]) if logged else {}
    case("dispatch record is record-only",
         record.get("mode") == "dispatch-record-only" and
         record.get("stream") == "dog", logged)
    quiet_dir = tempfile.mkdtemp(prefix="acedia-quiet-")
    env = make_env(quiet_dir, False)
    proc = subprocess.run([sys.executable, TARGET, "check"],
                          capture_output=True, text=True, env=env)
    case("no stall = quiet exit, nothing written",
         proc.returncode == 0 and proc.stdout == "" and
         not os.path.exists(env["ACEDIA_LOG"]),
         proc.stdout + proc.stderr)
    failed = [name for name, ok in RESULTS if not ok]
    print(f"acedia_test: {len(RESULTS) - len(failed)}/"
          f"{len(RESULTS)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
