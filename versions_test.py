#!/usr/bin/env python3
"""VERSION LEDGER TESTS — prove the ledger answers "which version is
live where" from its records, flags the exact 2026-12-24 failure
(two versions standing live on one venue), and refuses to answer
from an empty registry. The registry under test is a scratch file;
the real ledger is never touched.
Run: python3 versions_test.py — exit 0 only if every check passes.
"""
import os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import versions

failures = []


def check(label, condition, evidence):
    mark = "ok" if condition else "FAIL"
    print(f"[{mark}] {label} — {evidence}")
    if not condition:
        failures.append(label)


def run_tests():
    with tempfile.TemporaryDirectory() as directory:
        versions.REGISTRY_PATH = os.path.join(directory, "versions.json")
        sys.argv = ["versions.py", "live", "breakdown-video"]
        code = versions.main()
        check("empty registry answers NOT-RUN", code == 2, f"exit={code}")
        versions.run_add(["breakdown-video", "v1", "youtube", "live",
                          "video bW7cY-fhS60"])
        versions.run_add(["breakdown-video", "v2", "youtube", "live",
                          "video x896Bh_E86U"])
        entries = versions.load_registry()
        live_now = versions.current_live(entries, "breakdown-video")
        check("newest live record is the current answer",
              live_now["youtube"]["version"] == "v2",
              f"current={live_now['youtube']['version']}")
        code = versions.run_check(versions.load_registry())
        check("two versions standing live gets flagged", code == 1,
              f"exit={code}")
        versions.run_add(["breakdown-video", "v1", "youtube",
                          "superseded", "replaced by v2 on the channel"])
        code = versions.run_check(versions.load_registry())
        check("closing the old version clears the flag", code == 0,
              f"exit={code}")
        versions.run_add(["breakdown-video", "cooper-cut", "facebook",
                          "live", "FB post 28628374383505309"])
        code = versions.run_live(["breakdown-video"],
                                 versions.load_registry())
        check("live answers per venue without mixing them", code == 0,
              f"exit={code}")
        versions.run_add(["the-animals", "v1", "youtube", "unlisted",
                          "video HqoE1-n7azY"])
        code = versions.run_live(["the-animals"], versions.load_registry())
        check("an artifact with nothing live says so", code == 1,
              f"exit={code}")
        code = versions.run_where(["never-recorded"],
                                  versions.load_registry())
        check("unknown artifact is NOT-RUN", code == 2, f"exit={code}")
        code = versions.run_add(["x", "v1", "youtube", "bogus", "ev"])
        check("a bogus status is refused", code == 2, f"exit={code}")
    if failures:
        print(f"VERSION LEDGER TESTS: {len(failures)} FAILED")
        return 1
    print("VERSION LEDGER TESTS: all passed")
    return 0


if __name__ == "__main__":
    sys.exit(run_tests())
