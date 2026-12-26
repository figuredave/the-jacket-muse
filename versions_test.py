#!/usr/bin/env python3
"""VERSION LEDGER TESTS — prove the ledger answers "which version is
live where" from its records, flags the exact 2026-12-24 failure
(two versions standing live on one venue), refuses to answer from
an empty registry, and enforces the double-purpose field: a new
record without a purpose2 is refused, one with a purpose2 is
accepted, and records predating the field migrate to UNRECORDED
through the ledger's own write path. The registry under test is a
scratch file; the real ledger is never touched.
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
                          "the frozen script reference for later cuts",
                          "video bW7cY-fhS60"])
        versions.run_add(["breakdown-video", "v2", "youtube", "live",
                          "the animated teaching cut for new viewers",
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
                          "superseded", "kept as the v1 script reference",
                          "replaced by v2 on the channel"])
        code = versions.run_check(versions.load_registry())
        check("closing the old version clears the flag", code == 0,
              f"exit={code}")
        versions.run_add(["breakdown-video", "cooper-cut", "facebook",
                          "live", "the mirror's cut for the Facebook crowd",
                          "FB post 28628374383505309"])
        code = versions.run_live(["breakdown-video"],
                                 versions.load_registry())
        check("live answers per venue without mixing them", code == 0,
              f"exit={code}")
        versions.run_add(["the-animals", "v1", "youtube", "unlisted",
                          "the long cut held back for the narrated v2",
                          "video HqoE1-n7azY"])
        code = versions.run_live(["the-animals"], versions.load_registry())
        check("an artifact with nothing live says so", code == 1,
              f"exit={code}")
        code = versions.run_where(["never-recorded"],
                                  versions.load_registry())
        check("unknown artifact is NOT-RUN", code == 2, f"exit={code}")
        code = versions.run_add(["x", "v1", "youtube", "bogus",
                                 "a second purpose in words", "ev"])
        check("a bogus status is refused", code == 2, f"exit={code}")
        code = versions.run_add(["no-purpose", "v1", "youtube", "live",
                                 "evidence but no purpose2 at all"])
        check("a new record without purpose2 is refused", code == 2,
              f"exit={code}")
        entries = versions.load_registry()
        check("the refused record was never written",
              all(entry["artifact"] != "no-purpose" for entry in entries),
              f"records={len(entries)}")
        code = versions.run_add(["stamped", "v1", "youtube", "held",
                                 "UNRECORDED", "some evidence"])
        check("UNRECORDED is refused as a new record's purpose2",
              code == 2, f"exit={code}")
        want_purpose2 = "the frozen script reference for later cuts"
        first = versions.load_registry()[0]
        check("a record with purpose2 is accepted and keeps it",
              first["purpose2"] == want_purpose2,
              f"purpose2={first['purpose2']}")
        entries = versions.load_registry()
        entries.append({
            "artifact": "legacy-thing", "version": "v0",
            "venue": "github", "date": "2026-12-20", "status": "held",
            "evidence": "record written before the purpose2 field"})
        versions.save_registry(entries)
        code = versions.run_migrate()
        check("migration runs through the ledger's own write path",
              code == 0, f"exit={code}")
        entries = versions.load_registry()
        legacy = [entry for entry in entries
                  if entry["artifact"] == "legacy-thing"][0]
        check("a migrated old record reads UNRECORDED",
              legacy["purpose2"] == "UNRECORDED",
              f"purpose2={legacy['purpose2']}")
        first = entries[0]
        check("migration never overwrites a real purpose2",
              first["purpose2"] == want_purpose2,
              f"purpose2={first['purpose2']}")
        code = versions.run_check(versions.load_registry())
        check("ledger check still passes after migration", code == 0,
              f"exit={code}")
    if failures:
        print(f"VERSION LEDGER TESTS: {len(failures)} FAILED")
        return 1
    print("VERSION LEDGER TESTS: all passed")
    return 0


if __name__ == "__main__":
    sys.exit(run_tests())
