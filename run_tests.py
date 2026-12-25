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
PY = sys.executable
RESULTS = []


def case(name, ok, detail=""):
    RESULTS.append((name, ok))
    print("%s: %s%s" % ("PASS" if ok else "FAIL", name,
                        (" — " + detail) if detail and not ok else ""))


def run(script, cfg, *args):
    return subprocess.run(
        [PY, os.path.join(KIT, script), "--config", cfg] + list(args),
        capture_output=True, text=True)


def make_env(scratch, label):
    d = os.path.join(scratch, label)
    os.makedirs(d)
    with open(os.path.join(KIT, "gate-config.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    cfg["state_file"] = os.path.join(d, "state.json")
    cfg_path = os.path.join(d, "config.json")
    with open(cfg_path, "w", encoding="utf-8") as f:
        json.dump(cfg, f)
    return cfg_path


def main():
    scratch = tempfile.mkdtemp(prefix=".test-run-", dir=KIT)
    try:
        cfg = make_env(scratch, "dirty")

        r = run("gatekeeper.py", cfg, "canpost", "ghost", "youtube")
        case("canpost refuses an unknown item", r.returncode == 1)

        run("gatekeeper.py", cfg, "add", "vid-1", "My First Video")
        r = run("gatekeeper.py", cfg, "canpost", "vid-1", "youtube")
        case("canpost fails while unverified (no readings)",
             r.returncode == 1 and "unverified" in r.stdout)

        run("gatekeeper.py", cfg, "set", "vid-1",
            "source_platform_flag", "real")
        r = run("gatekeeper.py", cfg, "canpost", "vid-1", "youtube")
        case("canpost still fails with one of two readings",
             r.returncode == 1 and "description_review" in r.stdout)

        run("gatekeeper.py", cfg, "set", "vid-1",
            "description_review", "clean")
        r = run("gatekeeper.py", cfg, "check", "vid-1")
        case("check reports verified once all readings pass",
             "status: verified" in r.stdout)

        r = run("gatekeeper.py", cfg, "canpost", "vid-1", "youtube")
        case("canpost fails when venue rules are not on record",
             r.returncode == 1 and "rules-read" in r.stdout)

        run("gatekeeper.py", cfg, "venue", "youtube", "2026-01-15")
        r = run("gatekeeper.py", cfg, "canpost", "vid-1", "youtube")
        case("canpost passes: verified + venue rules on record",
             r.returncode == 0 and "PASS" in r.stdout)

        run("gatekeeper.py", cfg, "add", "vid-2", "Second Video")
        run("gatekeeper.py", cfg, "set", "vid-2",
            "source_platform_flag", "ai_generated")
        r = run("gatekeeper.py", cfg, "check", "vid-2")
        case("a wrong reading blocks the item",
             "status: blocked" in r.stdout)
        r = run("gatekeeper.py", cfg, "canpost", "vid-2", "youtube")
        case("canpost fails for a blocked item", r.returncode == 1)

        r = run("gatekeeper.py", cfg, "posted", "vid-1", "youtube",
                "2026-01-15", "https://example.com/vid-1")
        case("posted logs a compliant post", r.returncode == 0
             and "WARNING" not in r.stdout)

        run("gatekeeper.py", cfg, "posted", "vid-1", "youtube",
            "2026-01-15", "https://example.com/vid-1-again")
        r = run("patrol.py", cfg)
        case("patrol flags the same-day double post",
             r.returncode == 1 and "DOUBLE POST" in r.stdout)

        run("gatekeeper.py", cfg, "add", "vid-3", "Third Video")
        run("gatekeeper.py", cfg, "posted", "vid-3", "threads",
            "2026-01-15", "https://example.com/vid-3")
        r = run("patrol.py", cfg)
        case("patrol flags a post made while unverified",
             "UNVERIFIED POST" in r.stdout)
        case("patrol flags a post to a venue with no rules on record",
             "UNREAD VENUE" in r.stdout)

        cfg2 = make_env(scratch, "clean")
        run("gatekeeper.py", cfg2, "add", "ok-1", "Clean Video")
        run("gatekeeper.py", cfg2, "set", "ok-1",
            "source_platform_flag", "real")
        run("gatekeeper.py", cfg2, "set", "ok-1",
            "description_review", "clean")
        run("gatekeeper.py", cfg2, "venue", "youtube", "2026-01-15")
        run("gatekeeper.py", cfg2, "posted", "ok-1", "youtube",
            "2026-01-15", "https://example.com/ok-1")
        r = run("patrol.py", cfg2)
        case("patrol is quiet on a clean state",
             r.returncode == 0 and r.stdout.strip() == "")

        r = run("gatekeeper.py", cfg2, "status")
        case("status summarizes items, posts and venues",
             "verified 1" in r.stdout and "posts logged: 1" in r.stdout)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)

    failed = [n for n, ok in RESULTS if not ok]
    print("\n%d/%d cases passed" % (len(RESULTS) - len(failed),
                                    len(RESULTS)))
    if failed:
        print("failing: %s" % "; ".join(failed))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
