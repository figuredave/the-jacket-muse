#!/usr/bin/env python3
"""Tests for wishful.py — the hunter judged on fixture claims:
each of the four shapes (SELF, CIRCULAR, ABSENT, STALE) caught and
classified, a well-evidenced claim passing, a self-vouched streak
flagged SELF, a summary-of-summary flagged CIRCULAR. Fixtures only —
the real ledgers are never touched here.
"""
import json
import os
import sys
import tempfile
import zipfile
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import wishful

failures = []
TODAY = date(2026, 12, 25)


def check(label, condition, detail=""):
    if condition:
        print(f"PASS: {label}")
    else:
        print(f"FAIL: {label} — {detail}")
        failures.append(label)


def write_file(folder, name, text):
    path = os.path.join(folder, name)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return path


def write_json(folder, name, data):
    return write_file(folder, name, json.dumps(data, indent=1))


def build_estate(root):
    sandbox = os.path.join(root, "sandbox")
    kit = os.path.join(root, "kit")
    memory = os.path.join(root, "memory")
    for folder in (sandbox, kit, memory):
        os.makedirs(folder)
    homes = {"here": sandbox, "sandbox": sandbox, "kit": kit,
             "memory": memory, "root": root}
    write_file(sandbox, "hound.py", "# the hound\n")
    write_file(sandbox, "hound_test.py", "# the hound's suite\n")
    write_file(sandbox, "pup.py", "# the pup, untested\n")
    write_file(sandbox, "good.py", "# a good program\n")
    write_file(sandbox, "dup.py", "# a duplicated claim\n")
    write_file(sandbox, "closed.py", "# a properly closed claim\n")
    write_file(sandbox, "circ.py", "# a circular claim\n")
    write_json(sandbox, "titans.json", [
        {"name": "The Hound", "program": "hound.py",
         "evidence": "hound.py + hound_test.py on disk"},
        {"name": "The Pup", "program": "pup.py",
         "evidence": "pup.py on disk in the sandbox"},
    ])
    write_json(sandbox, "beat.json", {"beats": [
        {"name": "good patrol", "cadence_hours": 6},
        {"name": "old patrol", "cadence_hours": 6},
    ]})
    write_json(sandbox, "trustledger.json", {"streams": {
        "good-patrol": {
            "streak": 1, "best": 1, "last_failure": None,
            "last_clean": {"kind": "clean", "date": "2026-12-25",
                           "ref": "patrol-log.md GP-1 2026-12-25, "
                                  "quiet, read by Other Checker"},
            "history": [{"kind": "clean", "date": "2026-12-25",
                         "ref": "patrol-log.md GP-1 2026-12-25, "
                                "quiet, read by Other Checker"}]},
        "self-patrol": {
            "streak": 1, "best": 1, "last_failure": None,
            "last_clean": {"kind": "clean", "date": "2026-12-25",
                           "ref": "own-log.md SP-1 2026-12-25, "
                                  "quiet, read by Self Patrol"},
            "history": [{"kind": "clean", "date": "2026-12-25",
                         "ref": "own-log.md SP-1 2026-12-25, "
                                "quiet, read by Self Patrol"}]},
        "bare-patrol": {
            "streak": 1, "best": 1, "last_failure": None,
            "last_clean": {"kind": "clean", "date": "2026-12-25",
                           "ref": "patrol-log.md BP-1, quiet"},
            "history": [{"kind": "clean", "date": "2026-12-25",
                         "ref": "patrol-log.md BP-1, quiet"}]},
        "old-patrol": {
            "streak": 1, "best": 1, "last_failure": None,
            "last_clean": {"kind": "clean", "date": "2026-11-01",
                           "ref": "patrol-log.md OP-1 2026-11-01, "
                                  "quiet, read by Other Checker"},
            "history": [{"kind": "clean", "date": "2026-11-01",
                         "ref": "patrol-log.md OP-1 2026-11-01, "
                                "quiet, read by Other Checker"}]},
    }})
    write_json(sandbox, "versions.json", [
        {"artifact": "good.py", "version": "v1", "venue": "sandbox",
         "date": "2026-12-25", "status": "live",
         "evidence": "good.py on disk"},
        {"artifact": "good.py", "version": "v1", "venue": "kit",
         "date": "2026-12-25", "status": "live",
         "evidence": "good.py in the kit"},
        {"artifact": "ghost.py", "version": "v1", "venue": "sandbox",
         "date": "2026-12-25", "status": "live",
         "evidence": "ghost.py on disk"},
        {"artifact": "dup.py", "version": "v1", "venue": "sandbox",
         "date": "2026-12-24", "status": "live",
         "evidence": "dup.py first build"},
        {"artifact": "dup.py", "version": "v2", "venue": "sandbox",
         "date": "2026-12-25", "status": "live",
         "evidence": "dup.py second build"},
        {"artifact": "closed.py", "version": "v1", "venue": "sandbox",
         "date": "2026-12-24", "status": "live",
         "evidence": "closed.py first build"},
        {"artifact": "closed.py", "version": "v1", "venue": "sandbox",
         "date": "2026-12-25", "status": "superseded",
         "evidence": "replaced by v2"},
        {"artifact": "closed.py", "version": "v2", "venue": "sandbox",
         "date": "2026-12-25", "status": "live",
         "evidence": "closed.py second build"},
        {"artifact": "circ.py", "version": "v1", "venue": "sandbox",
         "date": "2026-12-25", "status": "live",
         "evidence": "per the morning summary digest, all good"},
    ])
    write_json(sandbox, "margin.json", {"limits": [
        {"name": "crew_cap",
         "practice": {"value": 4,
                      "basis": "MEMORY.md:2 — the standing crew"}},
        {"name": "cat_cap",
         "practice": {"value": 3,
                      "basis": "MEMORY.md:1 — cats per day"}},
        {"name": "unmeasured_cap", "practice": None},
    ]})
    write_json(sandbox, "state.json", {
        "updated": "2026-12-25",
        "pointers": {"claims_checklist": "missing-checklist.md"}})
    write_json(sandbox, "jacket-watch.json", {
        "updated": "2026-12-25",
        "repos": {"figuredave": {"stars": 1, "forks": 0}}})
    write_file(root, "MEMORY.md",
               "# Notes — cats three per day at most\n"
               "a filler line with nothing on it\n"
               "the hub stands at 7 stars by the last count\n")
    write_file(memory, "2026-12-25.md",
               "# Day file\n"
               "the pup.py rebuild passed its suite tonight, "
               "fully proven\n"
               "the pup is a standing fixture in the yard\n"
               "the pup.py gap stands: no test suite on record\n")
    write_file(kit, "good.py", "# a good program, kit edition\n")
    with zipfile.ZipFile(os.path.join(kit, "the-jacket.zip"),
                         "w") as archive:
        archive.write(os.path.join(kit, "good.py"), "good.py")
    return homes


def shapes_of(flags):
    return [flag["shape"] for flag in flags]


def flags_about(flags, needle):
    return [flag for flag in flags if needle in flag["claim"]]


def test_hunt_shapes(homes):
    flags, notes = wishful.run_hunt(homes, today=TODAY)
    shapes = shapes_of(flags)
    check("hunt runs with no NOT-RUN notes", not notes, str(notes))
    check("SELF caught: the self-vouched streak",
          any(flag["shape"] == "SELF" and "self-patrol" in flag["claim"]
              for flag in flags), str(shapes))
    check("CIRCULAR caught: the summary-of-summary live claim",
          any(flag["shape"] == "CIRCULAR" and "circ.py" in flag["claim"]
              for flag in flags), str(shapes))
    check("ABSENT caught: the suiteless titan on the roll",
          any(flag["shape"] == "ABSENT" and "Pup" in flag["claim"]
              for flag in flags), str(shapes))
    check("ABSENT caught: the ghost program claimed live",
          any(flag["shape"] == "ABSENT" and "ghost.py" in flag["claim"]
              for flag in flags), str(shapes))
    check("ABSENT caught: the unwitnessed clean",
          any(flag["shape"] == "ABSENT" and "bare-patrol" in flag["claim"]
              for flag in flags), str(shapes))
    check("ABSENT caught: the margin basis line without the value",
          any(flag["shape"] == "ABSENT" and "crew_cap" in flag["claim"]
              for flag in flags), str(shapes))
    check("ABSENT caught: the star claim the watch does not bear",
          any(flag["shape"] == "ABSENT" and "7 star" in flag["claim"]
              for flag in flags), str(shapes))
    check("ABSENT caught: the broken state pointer",
          any(flag["shape"] == "ABSENT"
              and "claims_checklist" in flag["claim"]
              for flag in flags), str(shapes))
    check("ABSENT caught: the day-file proof prose for the pup",
          any(flag["shape"] == "ABSENT"
              and flag["where"].startswith("memory/")
              for flag in flags), str(shapes))
    check("loose co-occurrence is not a claim: the standing fixture",
          not any("standing fixture" in flag["evidence"]
                  for flag in flags),
          str([flag["evidence"] for flag in flags]))
    check("a line reporting the gap is the cure, not a claim",
          not any("gap stands" in flag["evidence"]
                  for flag in flags),
          str([flag["evidence"] for flag in flags]))
    check("STALE caught: the old patrol streak",
          any(flag["shape"] == "STALE" and "old-patrol" in flag["claim"]
              for flag in flags), str(shapes))
    check("STALE caught: the superseded-but-live version",
          any(flag["shape"] == "STALE" and "dup.py v1" in flag["claim"]
              for flag in flags), str(shapes))
    check("the good titan is not flagged",
          not flags_about(flags, "Hound"), str(flags_about(flags, "Hound")))
    check("the good stream is not flagged",
          not flags_about(flags, "good-patrol"),
          str(flags_about(flags, "good-patrol")))
    check("the good live records are not flagged",
          not flags_about(flags, "good.py"),
          str(flags_about(flags, "good.py")))
    check("a version closed by a superseded record is not flagged",
          not flags_about(flags, "closed.py"),
          str(flags_about(flags, "closed.py")))
    check("the carried margin value is not flagged",
          not flags_about(flags, "cat_cap"),
          str(flags_about(flags, "cat_cap")))
    ranks = [wishful.SHAPE_RANK[shape] for shape in shapes]
    check("flags ranked SELF, CIRCULAR, ABSENT, STALE",
          ranks == sorted(ranks), str(shapes))
    check("every flag names its settling reading",
          all(flag["settling"] for flag in flags), "")


def test_judge_claim(homes):
    sandbox = homes["sandbox"]
    write_file(sandbox, "daily-digest.md",
               "# digest\nthe north gate held all night\n")
    write_file(sandbox, "old-note.md", "# a note\n")
    flag = wishful.judge_claim("anything at all", "", homes=homes,
                               today=TODAY)
    check("check: no evidence is ABSENT",
          flag and flag["shape"] == "ABSENT", str(flag))
    flag = wishful.judge_claim("anything at all", "nope.md entry 4",
                               homes=homes, today=TODAY)
    check("check: a citation to a missing file is ABSENT",
          flag and flag["shape"] == "ABSENT", str(flag))
    flag = wishful.judge_claim(
        "the hound suite passes",
        "hound-log.md HL-1, read by Hound", claimant="hound",
        homes=homes, today=TODAY)
    check("check: the claimant as its own witness is SELF",
          flag and flag["shape"] == "SELF", str(flag))
    flag = wishful.judge_claim(
        "the north gate held all night", "daily-digest.md",
        homes=homes, today=TODAY)
    check("check: the claim restated by its evidence is CIRCULAR",
          flag and flag["shape"] == "CIRCULAR", str(flag))
    flag = wishful.judge_claim(
        "the note says the gate held", "old-note.md dated 2026-10-01",
        homes=homes, today=TODAY)
    check("check: evidence older than the cadence is STALE",
          flag and flag["shape"] == "STALE", str(flag))
    flag = wishful.judge_claim(
        "the hound suite passes",
        "hound_test.py run 2026-12-25, read by Other Checker",
        claimant="hound", homes=homes, today=TODAY)
    check("check: a well-evidenced claim bears it",
          flag is None, str(flag))


def main():
    with tempfile.TemporaryDirectory() as root:
        homes = build_estate(root)
        test_hunt_shapes(homes)
        test_judge_claim(homes)
    if failures:
        print(f"wishful_test: {len(failures)} FAILURE(S)")
        return 1
    print("wishful_test: all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
