#!/usr/bin/env python3
"""RECONCILER TESTS — prove the hunter separates a same-day conflict
(one reading is simply wrong) from a stale pair (an old file never
updated), leaves agreeing measures alone, and never cries clean over
missing files. Scratch files only; no real memory is touched.
Run: python3 reconcile_test.py — exit 0 only if every check passes.
"""
import os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import reconcile

failures = []


def check(label, condition, evidence):
    mark = "ok" if condition else "FAIL"
    print(f"[{mark}] {label} — {evidence}")
    if not condition:
        failures.append(label)


FILE_A = """# Memory A
On 2026-12-25 the hub held 12 public repos and 13 venues.
The kit has 1 star so far, counted 2026-12-25.
Single is $65 now; the Single fee becomes $55 in January.
"""
FILE_B = """# Memory B
On 2026-12-25 the hub held 13 public repos and 13 venues.
"""
FILE_C = """# Memory C
Back on 2026-12-20 the kit had 0 stars and the hub held 9 repos.
"""


def write_file(directory, name, text):
    path = os.path.join(directory, name)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return path


def run_tests():
    with tempfile.TemporaryDirectory() as directory:
        path_a = write_file(directory, "a.md", FILE_A)
        path_b = write_file(directory, "b.md", FILE_B)
        path_c = write_file(directory, "c.md", FILE_C)
        readings = []
        for path in (path_a, path_b, path_c):
            readings.extend(reconcile.extract_readings(path))
        contested = reconcile.group_contested(readings)
        check("repos measure is contested", "repos" in contested,
              f"contested={sorted(contested)}")
        check("venues measure agrees and is left alone",
              "venues" not in contested, "13 venues in both files")
        check("one line naming two fees is a change, not a conflict",
              "fee (Single)" not in contested,
              f"contested={sorted(contested)}")
        repo_group = contested.get("repos", [])
        check("repos pair is a same-day conflict",
              reconcile.classify(repo_group) == "SAME-DAY CONFLICT",
              reconcile.classify(repo_group))
        star_group = contested.get("stars", [])
        check("stars pair is stale, not a conflict",
              reconcile.classify(star_group) == "STALE PAIR",
              reconcile.classify(star_group))
        newest = reconcile.newest_reading(star_group)
        check("newest stale reading named",
              newest is not None and newest["value"] == 1,
              f"newest={newest['value'] if newest else None}")
        code = reconcile.run_scan([path_a, path_b, path_c])
        check("scan exits 1 on contested pairs", code == 1, f"exit={code}")
        code = reconcile.run_scan([path_b])
        check("single agreeing file exits 0", code == 0, f"exit={code}")
        code = reconcile.run_scan([os.path.join(directory, "gone.md")])
        check("no readable files is NOT-RUN", code == 2, f"exit={code}")
    if failures:
        print(f"RECONCILER TESTS: {len(failures)} FAILED")
        return 1
    print("RECONCILER TESTS: all passed")
    return 0


if __name__ == "__main__":
    sys.exit(run_tests())
