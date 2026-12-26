#!/usr/bin/env python3
"""Tests for THE VIRUS PROTOCOL (virus.py) — fixture registries only.
Each seeded signature shape is planted in a miniature home and must be
detected; exposure must trace through a chained log; a quarantine flag
must be respected by a later scan; a cure must verify and immunize;
a clean home must scan clean. Run: virus_test.py (exit 0 = all pass).
"""
import json
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import virus

RESULTS = []


def check(name, condition):
    RESULTS.append((name, bool(condition)))
    print(f"{'PASS' if condition else 'FAIL'}  {name}")


def write_json(folder, name, data):
    with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
        json.dump(data, f)


def write_text(folder, name, text):
    with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
        f.write(text)


def fresh_home(prefix):
    home = tempfile.mkdtemp(prefix=prefix)
    kit = os.path.join(home, "kit")
    os.makedirs(kit)
    return home, kit


def seed_mirror(home, stale):
    write_text(home, "checklist.md", "mirror\n")
    write_json(home, "state.json", {
        "pointers": {"claims_checklist": os.path.join(home,
                                                      "checklist.md")},
        "rebuild_queue": []})
    base = os.path.getmtime(os.path.join(home, "state.json"))
    if stale:
        older = base - 1000
        os.utime(os.path.join(home, "checklist.md"), (older, older))
    else:
        fresher = base + 1000
        os.utime(os.path.join(home, "checklist.md"), (fresher, fresher))


def build_infected_home():
    home, kit = fresh_home("virus-infected-")
    write_json(home, "versions.json", [
        {"artifact": "widget", "version": "v1", "venue": "github",
         "status": "live", "evidence": "release v1"},
        {"artifact": "widget", "version": "v2", "venue": "github",
         "status": "live", "evidence": "release v2"},
        {"artifact": "gadget", "version": "v1", "venue": "github",
         "status": "live", "evidence": "release v1"},
        {"artifact": "gadget", "version": "v1", "venue": "github",
         "status": "superseded", "evidence": "replaced"},
        {"artifact": "gadget", "version": "v1", "venue": "github",
         "status": "live", "evidence": "back again, no reason recorded"},
    ])
    write_json(home, "gate.json", {"videos": {
        "abc123XYZ09": {"name": "Half Read", "desc_check": "clean",
                        "studio_ai": None, "posted": []},
        "full1234567": {"name": "Full Read", "desc_check": "clean",
                        "studio_ai": "No", "posted": []}}, "venues": {}})
    write_json(home, "trustledger.json", {"streams": {
        "patrol": {"streak": 4, "best": 4, "history": [
            {"kind": "clean", "ref": "log 1"}, {"kind": "failure",
             "ref": "log 2"}, {"kind": "clean", "ref": "log 3"}]}}})
    seed_mirror(home, stale=True)
    write_json(home, "spine.json", {
        "organs": [{"program": "ghost.py", "vertebra": "readings"}],
        "vertebrae": [], "floating": []})
    write_json(home, "virus.json", {"signatures": [], "cases": []})
    write_text(home, "thing.py", "print('original')\n")
    write_text(kit, "thing.py", "print('adapted, unrecorded')\n")
    newer = os.path.getmtime(os.path.join(home, "thing.py")) + 100
    os.utime(os.path.join(kit, "thing.py"), (newer, newer))
    write_text(home, "chapters.jsonl",
               '{"entry": "carried: widget v1 and v2 both live"}\n')
    return home, kit


def build_clean_home():
    home, kit = fresh_home("virus-clean-")
    write_json(home, "versions.json", [
        {"artifact": "widget", "version": "v1", "venue": "github",
         "status": "superseded", "evidence": "replaced by v2"},
        {"artifact": "widget", "version": "v2", "venue": "github",
         "status": "live", "evidence": "release v2"}])
    write_json(home, "gate.json", {"videos": {
        "full1234567": {"name": "Full", "desc_check": "clean",
                        "studio_ai": "No", "posted": []}}, "venues": {}})
    write_json(home, "trustledger.json", {"streams": {
        "patrol": {"streak": 2, "best": 3, "history": [
            {"kind": "failure", "ref": "log 1"},
            {"kind": "clean", "ref": "log 2"},
            {"kind": "clean", "ref": "log 3"}]}}})
    seed_mirror(home, stale=False)
    write_text(home, "real.py", "print('x')\n")
    write_json(home, "spine.json", {
        "organs": [{"program": "real.py", "vertebra": "readings"}],
        "vertebrae": [], "floating": []})
    write_json(home, "virus.json", {"signatures": [], "cases": []})
    write_text(home, "thing.py", "print('same')\n")
    write_text(kit, "thing.py", "print('same')\n")
    return home, kit


def signatures_found(infections):
    return {item["signature"] for item in infections}


def main():
    home, kit = build_infected_home()
    os.environ["VIRUS_HOME"] = home
    os.environ["VIRUS_KIT"] = kit
    infections, missing = virus.run_detectors(home)
    found = signatures_found(infections)
    check("no registry NOT-RUN in fixture", missing == [])
    check("double-live detected", "double-live" in found)
    check("superseded-still-live detected",
          "superseded-still-live" in found)
    check("ledger-drift detected", "ledger-drift" in found)
    check("kit-ahead-edition detected", "kit-ahead-edition" in found)
    check("stale-mirror detected", "stale-mirror" in found)
    check("dangling-pointer detected", "dangling-pointer" in found)
    check("sourceless-reading detected", "sourceless-reading" in found)

    target = [i for i in infections if i["signature"] == "double-live"][0]
    exposure = virus.trace_exposure(home, target)
    check("exposure traced through a log",
          any(hit["where"].startswith("chapters.jsonl") for hit in exposure))

    check("quarantine writes the flag",
          virus.do_quarantine(home, target["id"]) == 0)
    check("later scan respects the flag",
          target["id"] in virus.quarantined_ids(home))
    check("verify refuses an uncured infection",
          virus.do_verify(home, target["id"]) == 1)
    check("immunize refuses before cure",
          virus.do_immunize(home, target["id"], "premature") == 1)

    records = virus.load_json(home, "versions.json")
    for record in records:
        if record["artifact"] == "widget" and record["version"] == "v1":
            record["status"] = "superseded"
    write_json(home, "versions.json", records)
    check("verify passes after the owner's cure",
          virus.do_verify(home, target["id"]) == 0)
    check("immunize writes the case",
          virus.do_immunize(home, target["id"],
                            "versions.py marked v1 superseded") == 0)
    book = virus.load_json(home, "virus.json")
    check("case stands in virus.json",
          len(book.get("cases", [])) == 1 and
          any(s.get("origin") == "case" for s in book["signatures"]))
    shutil.rmtree(home)

    clean_home, clean_kit = build_clean_home()
    os.environ["VIRUS_HOME"] = clean_home
    os.environ["VIRUS_KIT"] = clean_kit
    clean_infections, _ = virus.run_detectors(clean_home)
    check("clean registry scans clean", clean_infections == [])
    check("clean scan exits 0", virus.scan(clean_home) == 0)
    shutil.rmtree(clean_home)

    failed = [name for name, ok in RESULTS if not ok]
    print(f"\n{len(RESULTS) - len(failed)}/{len(RESULTS)} checks pass")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
