#!/usr/bin/env python3
"""DIGEST TESTS — prove the skeleton writer counts a repeated bark
once with its repeat count (the 2026-12-25 Rabbit wound: the same
three barks logged three times), pulls escalations out first, and
answers NOT-RUN over a missing day file. Scratch files only.
Run: python3 digest_test.py — exit 0 only if every check passes.
"""
import os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import digest

failures = []


def check(label, condition, evidence):
    mark = "ok" if condition else "FAIL"
    print(f"[{mark}] {label} — {evidence}")
    if not condition:
        failures.append(label)


DAY_TEXT = """# Day file
- Rabbit patrol 18:49 — BARK BoWuX0zxrr0 posted same-day to two venues
- Rabbit patrol 20:19 — BARK BoWuX0zxrr0 posted same-day to two venues
- Rabbit patrol 21:19 — BARK BoWuX0zxrr0 posted same-day to two venues
- [medic-escalation] dog_barks: patrol stream held, human ruling needed
- [event|high] CATEGORY PASS batch 1 DONE — 10 already correct
- [event|medium] THE COSPLAY REPO — QUEUED behind the running browser task
- a plain note about lunch with no signal in it
"""


def run_tests():
    with tempfile.TemporaryDirectory() as directory:
        day_path = os.path.join(directory, "day.md")
        with open(day_path, "w", encoding="utf-8") as handle:
            handle.write(DAY_TEXT)
        sections, totals = digest.digest_lines(DAY_TEXT.splitlines())
        check("three identical barks counted as lines", totals["bark"] == 3,
              f"bark lines={totals['bark']}")
        bark_bucket = sections["bark"]
        check("identical barks deduped to one unique line",
              len(bark_bucket) == 1, f"unique={len(bark_bucket)}")
        only_bark = next(iter(bark_bucket.values()))
        check("the deduped bark carries its repeat count",
              only_bark["count"] == 3, f"count={only_bark['count']}")
        check("escalation pulled out", totals["escalation"] == 1,
              f"escalations={totals['escalation']}")
        check("done line classified", totals["done"] == 1,
              f"done={totals['done']}")
        check("queued line classified open", totals["open"] == 1,
              f"open={totals['open']}")
        code = digest.run_digest([day_path])
        check("digest of a real file exits clean", code == 0, f"exit={code}")
        code = digest.run_digest([os.path.join(directory, "gone.md")])
        check("missing day file is NOT-RUN", code == 2, f"exit={code}")
    if failures:
        print(f"DIGEST TESTS: {len(failures)} FAILED")
        return 1
    print("DIGEST TESTS: all passed")
    return 0


if __name__ == "__main__":
    sys.exit(run_tests())
