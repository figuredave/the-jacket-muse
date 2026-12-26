#!/usr/bin/env python3
"""Tests for keeper.py — miniature ledgers and originals in a temp
city. Covers: dropped item found with both references, recovery
applied for a bookkeeping class, gate reading refused backfill
(gate.json byte-identical), proof-thin flagging, contradiction
queued, indeterminate trust recovery proposed but never applied.
Run: keeper_test.py — exit 0 when every check passes.
"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import keeper


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def build_city(root):
    sandbox = os.path.join(root, "sandbox")
    home = root
    write(os.path.join(sandbox, "versions.json"), json.dumps([
        {"artifact": "kit", "version": "v0.1", "venue": "github",
         "date": "2026-12-25", "status": "live",
         "evidence": "old record"},
        {"artifact": "kit", "version": "v0.1", "venue": "github",
         "date": "2026-12-25", "status": "superseded",
         "evidence": "conflicting second record"},
        {"artifact": "widget.py", "version": "v1", "venue": "sandbox",
         "date": "2026-12-25", "status": "live", "evidence": "built"},
    ]))
    write(os.path.join(sandbox, "widget.py"), "# widget\n")
    write(os.path.join(sandbox, "gadget.py"), "# gadget\n")
    write(os.path.join(sandbox, "trustledger.json"), json.dumps(
        {"streams": {"dog-patrol": {"history": [
            {"kind": "clean", "ref": "dog-patrol-log.md DP-2026-000"}]},
            "eagle-patrol": {"history": []}}}))
    write(os.path.join(sandbox, "dog-patrol-log.md"),
          "- DP-2026-000 | baseline run, quiet\n"
          "- DP-2026-001 | patrol completed, quiet\n")
    write(os.path.join(sandbox, "eagle-patrol-log.md"),
          "- EP-2026-001 | RECONCILIATION entry by Walk 27\n"
          "- EP-2026-002 | CRASH RECORD: run failed, grew from "
          "EP-2026-001's state\n"
          "- EP-2026-003 | RECONCILIATION entry by Walk 50\n")
    write(os.path.join(sandbox, "gate.json"), json.dumps(
        {"videos": {"abc123": {"desc_check": "clean",
                               "studio_ai": "No"},
                    "def456": {"desc_check": "", "studio_ai": ""}},
         "venues": {}}))
    gate_bytes = open(os.path.join(sandbox, "gate.json"), "rb").read()
    write(os.path.join(sandbox, "grants.json"),
          json.dumps({"grants": [{"id": "g1"}]}))
    write(os.path.join(sandbox, "neverlost.jsonl"), "")
    write(os.path.join(home, "memory", "2026-12-25.md"),
          "- KIT v0.2 LIVE: github.com/figuredave/kit/releases/tag/"
          "v0.2 is published\n"
          "- GADGET BUILT: gadget.py built tonight, tests pass\n"
          "- gate.json 2 videos (1 verified_real / 0 ai_out / "
          "0 held_blank_ai / 0 provisional) per the walk\n")
    write(os.path.join(home, "workspace", "exit-handover.md"), "")
    config = {"sandbox": sandbox, "home": home,
              "day_glob": os.path.join(home, "memory", "2026-12-*.md"),
              "diary": os.path.join(home, "workspace",
                                    "exit-handover.md"),
              "proof_shots": os.path.join(root, "proof-shots"),
              "kit": os.path.join(root, "kit"),
              "shots_python": os.path.join(root, "no-venv", "python")}
    return config, gate_bytes


def fake_recorders(calls):
    def record_versions(_config, item):
        calls.append(("versions", item["artifact"], item["version"]))
        return True, "stub recorded"

    def record_trust(_config, item):
        calls.append(("trust", item["stream"], item["kind"]))
        return True, "stub recorded"

    return {"versions-add": record_versions,
            "trust-record": record_trust}


def main():
    failures = []

    def check(name, condition):
        print(("PASS " if condition else "FAIL ") + name)
        if not condition:
            failures.append(name)

    with tempfile.TemporaryDirectory() as root:
        config, gate_bytes = build_city(root)
        calls = []
        summary, _code = keeper.run_sweep(
            config=config, capture=False,
            recorders=fake_recorders(calls))
        recovery = json.loads(open(os.path.join(
            config["sandbox"], "keeper-recovery.json")).read())
        fixes = open(os.path.join(
            config["sandbox"], "keeper-fixes.md")).read()

        recovery_items = recovery
        check("dropped release found",
              any(r["artifact"] == "kit" and r["version"] == "v0.2"
                  for r in recovery_items))
        check("dropped release carries both references",
              any(r.get("reference", "").startswith("memory/")
                  for r in recovery_items))
        check("bookkeeping recovery applied via citizen",
              ("versions", "kit", "v0.2") in calls)
        check("missed work (gadget.py) recovered",
              ("versions", "gadget.py", "v1") in calls)
        check("dropped trust event applied as clean",
              ("trust", "dog-patrol", "clean") in calls)
        check("crash on its own entry line applied as failure",
              ("trust", "eagle-patrol", "failure") in calls)
        check("mention inside a crash record not misclassified",
              sum(1 for r in recovery_items
                  if r["ledger"] == "trustledger"
                  and "EP-2026-001" in r.get("evidence", "")) == 1
              and all(r.get("applicable") is False
                      for r in recovery_items
                      if "EP-2026-001" in r.get("evidence", "")))
        check("indeterminate recovery proposed in recovery file",
              any(r["ledger"] == "trustledger"
                  and r.get("applicable") is False
                  for r in recovery_items))
        check("gate.json byte-identical (no prose backfill)",
              open(os.path.join(config["sandbox"], "gate.json"),
                   "rb").read() == gate_bytes)
        check("gate gap flagged UNRECOVERABLE-BY-PROSE",
              "UNRECOVERABLE-BY-PROSE" in fixes)
        check("conflicting versions records queued",
              "conflicting records for kit v0.1" in fixes)
        check("proof-thin flagged for github claims",
              summary["proof_thin"] >= 1)
        check("summary counts dropped",
              summary["dropped"] >= 3)
    print(f"{len(failures)} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
