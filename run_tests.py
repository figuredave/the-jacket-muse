#!/usr/bin/env python3
"""THE JACKET — self-test.

Exercises gatekeeper.py and patrol.py end to end in a scratch directory:
an unverified item is refused, readings open the gate, a venue without a
rules-read date refuses, posts log, and the patrol flags a double post,
an unverified post, and an unread-venue post — then goes quiet on a
clean state.

Run:  python3 run_tests.py
Prints PASS/FAIL per case and a summary. Exits 1 if any case fails.
Python standard library only.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

KIT = os.path.dirname(os.path.abspath(__file__))
PYTHON = sys.executable
RESULTS = []


def case(name, ok, detail=""):
    RESULTS.append((name, ok))
    suffix = (" — " + detail) if detail and not ok else ""
    print("%s: %s%s" % ("PASS" if ok else "FAIL", name, suffix))


def run(script, cfg, *args):
    return subprocess.run(
        [PYTHON, os.path.join(KIT, script), "--config", cfg] + list(args),
        capture_output=True, text=True)


def make_env(scratch, label):
    env_dir = os.path.join(scratch, label)
    os.makedirs(env_dir)
    with open(os.path.join(KIT, "gate-config.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    cfg["state_file"] = os.path.join(env_dir, "state.json")
    cfg_path = os.path.join(env_dir, "config.json")
    with open(cfg_path, "w", encoding="utf-8") as f:
        json.dump(cfg, f)
    return cfg_path


def main():
    scratch = tempfile.mkdtemp(prefix=".test-run-", dir=KIT)
    try:
        cfg = make_env(scratch, "dirty")

        result = run("gatekeeper.py", cfg, "canpost", "ghost", "youtube")
        case("canpost refuses an unknown item", result.returncode == 1)

        run("gatekeeper.py", cfg, "add", "vid-1", "My First Video")
        result = run("gatekeeper.py", cfg, "canpost", "vid-1", "youtube")
        case("canpost fails while unverified (no readings)",
             result.returncode == 1 and "unverified" in result.stdout)

        run("gatekeeper.py", cfg, "set", "vid-1",
            "source_platform_flag", "real")
        result = run("gatekeeper.py", cfg, "canpost", "vid-1", "youtube")
        case("canpost still fails with one of two readings",
             result.returncode == 1 and "description_review" in result.stdout)

        run("gatekeeper.py", cfg, "set", "vid-1",
            "description_review", "clean")
        result = run("gatekeeper.py", cfg, "check", "vid-1")
        case("check reports verified once all readings pass",
             "status: verified" in result.stdout)

        result = run("gatekeeper.py", cfg, "canpost", "vid-1", "youtube")
        case("canpost fails when venue rules are not on record",
             result.returncode == 1 and "rules-read" in result.stdout)

        run("gatekeeper.py", cfg, "venue", "youtube", "2026-01-15")
        result = run("gatekeeper.py", cfg, "canpost", "vid-1", "youtube")
        case("canpost passes: verified + venue rules on record",
             result.returncode == 0 and "PASS" in result.stdout)

        run("gatekeeper.py", cfg, "add", "vid-2", "Second Video")
        run("gatekeeper.py", cfg, "set", "vid-2",
            "source_platform_flag", "ai_generated")
        result = run("gatekeeper.py", cfg, "check", "vid-2")
        case("a wrong reading blocks the item",
             "status: blocked" in result.stdout)
        result = run("gatekeeper.py", cfg, "canpost", "vid-2", "youtube")
        case("canpost fails for a blocked item", result.returncode == 1)

        result = run("gatekeeper.py", cfg, "posted", "vid-1", "youtube",
                "2026-01-15", "https://example.com/vid-1")
        case("posted logs a compliant post", result.returncode == 0
             and "WARNING" not in result.stdout)

        run("gatekeeper.py", cfg, "posted", "vid-1", "youtube",
            "2026-01-15", "https://example.com/vid-1-again")
        result = run("patrol.py", cfg)
        case("patrol flags the same-day double post",
             result.returncode == 1 and "DOUBLE POST" in result.stdout)

        run("gatekeeper.py", cfg, "add", "vid-3", "Third Video")
        run("gatekeeper.py", cfg, "posted", "vid-3", "threads",
            "2026-01-15", "https://example.com/vid-3")
        result = run("patrol.py", cfg)
        case("patrol flags a post made while unverified",
             "UNVERIFIED POST" in result.stdout)
        case("patrol flags a post to a venue with no rules on record",
             "UNREAD VENUE" in result.stdout)

        cfg2 = make_env(scratch, "clean")
        run("gatekeeper.py", cfg2, "add", "ok-1", "Clean Video")
        run("gatekeeper.py", cfg2, "set", "ok-1",
            "source_platform_flag", "real")
        run("gatekeeper.py", cfg2, "set", "ok-1",
            "description_review", "clean")
        run("gatekeeper.py", cfg2, "venue", "youtube", "2026-01-15")
        run("gatekeeper.py", cfg2, "posted", "ok-1", "youtube",
            "2026-01-15", "https://example.com/ok-1")
        result = run("patrol.py", cfg2)
        case("patrol is quiet on a clean state",
             result.returncode == 0 and result.stdout.strip() == "")

        result = run("gatekeeper.py", cfg2, "status")
        case("status summarizes items, posts and venues",
             "verified 1" in result.stdout and "posts logged: 1" in result.stdout)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)

    failed = [n for n, ok in RESULTS if not ok]
    passed = len(RESULTS) - len(failed)
    print("\n%d/%d cases passed" % (passed, len(RESULTS)))
    if failed:
        print("failing: %s" % "; ".join(failed))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
