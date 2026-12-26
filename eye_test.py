#!/usr/bin/env python3
"""ALL-SEEING EYE TESTS — a miniature body in a scratch directory:
every source present and readable, the view ordered by severity,
a missing source named as a blind spot with its reason, a stale
source gone dark by cadence, and the header count honest throughout.
The real body is never touched.
Run: python3 eye_test.py — exit 0 only if every check passes.
"""
import json, os, sys, tempfile
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import eye

EASTERN = ZoneInfo("America/New_York")
failures = []


def check(label, condition, evidence):
    mark = "ok" if condition else "FAIL"
    print(f"[{mark}] {label} — {evidence}")
    if not condition:
        failures.append(label)


def write(directory, name, payload):
    path = os.path.join(directory, name)
    with open(path, "w", encoding="utf-8") as handle:
        if isinstance(payload, str):
            handle.write(payload)
        else:
            json.dump(payload, handle)
    return path


def write_jsonl(directory, name, rows):
    path = os.path.join(directory, name)
    with open(path, "w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps({"entry": row}) + "\n")
    return path


def dog_log(moment):
    stamp = moment.strftime("%Y-%m-%d %H:%M")
    return ("# Dog patrol log\n\n"
            f"## DP-2026-001 — {stamp} EST\n"
            "videos_patrolled=4 | result=quiet | fence clean\n")


def build_body(directory, day_directory):
    """Fourteen sources, each small and legible: a margin BREACH,
    a trust stream at zero, a double-live version, an unlearned
    loss, an untasted brew, an unrouted signal, a spine fracture,
    a held stream, a day-file escalation — and healthy counts
    underneath that must not push any of it off the screen."""
    write(directory, "gate.json", {
        "videos": {
            "v1": {"desc_check": "clean", "studio_ai": "No"},
            "v2": {"desc_check": "clean", "studio_ai": "No"},
            "v3": {"desc_check": "ai_marked", "studio_ai": "Yes"},
            "v4": {"desc_check": None, "studio_ai": None}},
        "venues": {"youtube": {}, "facebook": {}}})
    write(directory, "versions.json", [
        {"artifact": "kit", "version": "v1", "venue": "github",
         "status": "live", "date": "2026-12-25"},
        {"artifact": "kit", "version": "v2", "venue": "github",
         "status": "live", "date": "2026-12-25"},
        {"artifact": "door", "version": "v1", "venue": "github",
         "status": "live", "date": "2026-12-25"},
        {"artifact": "old", "version": "v1", "venue": "github",
         "status": "live", "date": "2026-12-24"},
        {"artifact": "old", "version": "v1", "venue": "github",
         "status": "superseded", "date": "2026-12-25"}])
    write(directory, "trustledger.json", {"streams": {
        "alpha": {"streak": 3, "last_clean": {"date": "2026-12-25"}},
        "beta": {"streak": 0,
                 "last_failure": {"date": "2026-12-25"}}}})
    write(directory, "margin.json", {"limits": [
        {"name": "cap", "direction": "max", "limit": 4,
         "rule": "minus_one", "practice": {"value": 9}},
        {"name": "gap", "direction": "min", "limit": 3,
         "rule": "plus_one", "practice": {"value": 5}}]})
    write(directory, "balance.json", {
        "faders": {"speed": {"needle": 65, "locked": False}},
        "moves": []})
    write(directory, "redeem-cases.json", {"streams": {
        "posting": {"status": "in redemption", "failures": [{}]}}})
    write(directory, "redeem.py",
          "import sys\n"
          "print('EVIDENCE: posting')\n"
          "print('TERMS MET: 1/3')\n")
    write_jsonl(directory, "neverlost.jsonl", [
        {"name": "old loss", "left": "a standing law"},
        {"name": "fresh loss", "left": ""}])
    write_jsonl(directory, "pot-log.jsonl", [
        {"act": "brew", "candidate": "alpha-brew", "result": "CANDIDATE"},
        {"act": "brew", "candidate": "beta-brew", "result": "CANDIDATE"},
        {"act": "taste", "candidate": "beta-brew", "result": "PASS"}])
    write_jsonl(directory, "nervous.jsonl", [
        {"kind": "SIGNAL", "signal_id": "NS-1",
         "signal_class": "ESCALATION"},
        {"kind": "SIGNAL", "signal_id": "NS-2", "signal_class": "BARK"},
        {"kind": "DELIVERED", "signal_id": "NS-1"},
        {"kind": "UNROUTED", "signal_id": "NS-2"}])
    write(directory, "spine.py",
          "import sys\n"
          "print('FRACTURE: vertebra gate.json unreadable')\n"
          "sys.exit(1)\n")
    write(directory, "dog-patrol-log.md", dog_log(datetime.now(EASTERN)))
    today = datetime.now(EASTERN).strftime("%Y-%m-%d")
    write(directory, "jacket-watch.json", {
        "updated": today,
        "repos": {"figuredave/kit": {"stars": 1, "forks": 0,
                                     "open_prs": 0, "open_issues": 0}}})
    write(directory, "medic-state.json", {
        "held": {"patrol": {"since": "2026-12-25",
                            "incident": "dog_barks:2026-12-25"}},
        "incidents": {}})
    write(day_directory, today + ".md",
          "- [medic-escalation] a seeded escalation for the eye\n")


def point_eye(directory, day_directory):
    eye.HOME = directory
    eye.DAY_DIR = day_directory


def run_tests():
    with tempfile.TemporaryDirectory() as directory:
        day_directory = os.path.join(directory, "memory")
        os.mkdir(day_directory)
        build_body(directory, day_directory)
        point_eye(directory, day_directory)
        results = eye.collect()
        by_source = {item["source"]: item for item in results}
        seen = [item for item in results if item["seen"]]
        check("full view sees everything", len(seen) == 14,
              f"seen={len(seen)} of {len(results)}")
        view = eye.render(results)
        check("header count honest", "SEES 14 OF 14" in view,
              view.splitlines()[1])
        breach_at = view.index("margin:")
        zero_at = view.index("trust:")
        healthy_at = view.index("gate:")
        check("severity order: breach before zero before healthy",
              breach_at < zero_at < healthy_at,
              f"margin@{breach_at} trust@{zero_at} gate@{healthy_at}")
        check("margin breach at severity 1",
              by_source["margin"]["severity"] == 1
              and "BREACH: cap" in by_source["margin"]["line"],
              by_source["margin"]["line"])
        check("double-live flag named",
              by_source["versions"]["severity"] == 2
              and "kit on github: v1+v2" in by_source["versions"]["line"],
              by_source["versions"]["line"])
        check("append-only ledger read latest-wins",
              "old on github" not in by_source["versions"]["line"],
              "a superseded record later in the ledger clears the "
              "earlier live — 'old' must not be flagged")
        check("zero stream named",
              "AT ZERO: beta" in by_source["trust"]["line"],
              by_source["trust"]["line"])
        check("gate counts read",
              "verified_real=2" in by_source["gate"]["line"]
              and "provisional=1" in by_source["gate"]["line"],
              by_source["gate"]["line"])
        check("redeem progress scored at source",
              "terms 1/3" in by_source["redeem"]["line"],
              by_source["redeem"]["line"])
        check("unlearned loss flagged",
              by_source["neverlost"]["severity"] == 2
              and "1 unlearned" in by_source["neverlost"]["line"],
              by_source["neverlost"]["line"])
        check("untasted brew flagged",
              "UNTASTED: alpha-brew" in by_source["pot"]["line"],
              by_source["pot"]["line"])
        check("unrouted signal counted",
              "1 unrouted" in by_source["nervous"]["line"],
              by_source["nervous"]["line"])
        check("spine fracture at severity 1",
              by_source["spine"]["severity"] == 1
              and "FRACTURE" in by_source["spine"]["line"],
              by_source["spine"]["line"])
        check("held stream at severity 1",
              by_source["medic"]["severity"] == 1
              and "HELD" in by_source["medic"]["line"],
              by_source["medic"]["line"])
        check("day-file escalation at severity 1",
              by_source["day-file"]["severity"] == 1
              and "1 escalation line(s)" in by_source["day-file"]["line"],
              by_source["day-file"]["line"])
        # Blind spot: the nervous system goes missing.
        os.remove(os.path.join(directory, "nervous.jsonl"))
        results = eye.collect()
        by_source = {item["source"]: item for item in results}
        view = eye.render(results)
        check("missing source becomes a named blind spot",
              not by_source["nervous"]["seen"]
              and "SEES 13 OF 14" in view
              and "nervous" in by_source["nervous"]["blind"],
              by_source["nervous"]["blind"])
        # Staleness: the Dog has not patrolled in three days.
        old = datetime.now(EASTERN) - timedelta(days=3)
        write(directory, "dog-patrol-log.md", dog_log(old))
        results = eye.collect()
        by_source = {item["source"]: item for item in results}
        check("stale source goes dark with its reason",
              not by_source["dog"]["seen"]
              and "stale" in by_source["dog"]["blind"],
              by_source["dog"]["blind"])
        # Watch: a single source, drilled in.
        item = eye.READERS["gate"]()
        check("watch reads one source",
              item["seen"] and "2 venues on record" in item["line"],
              item["line"])


def main():
    run_tests()
    if failures:
        print(f"\n{len(failures)} FAILING: {failures}")
        return 1
    print("\nALL EYE TESTS PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
