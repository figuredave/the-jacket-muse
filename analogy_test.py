#!/usr/bin/env python3
"""ANALOGY TESTS — prove the gates bite: an unmapped transfer stays
labelled in check output, a four-field mapping flips it, calibration
math is exact on planted hits/misses, and depth is refused on a
self-rating, granted only on artefact + external test both verified,
and refused when the artefact file does not exist. Scratch only.
Run: python3 analogy_test.py — exit 0 only if every check passes.
"""
import json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import analogy

failures = []


def check(label, condition, evidence):
    mark = "ok" if condition else "FAIL"
    print(f"[{mark}] {label} — {evidence}")
    if not condition:
        failures.append(label)


def main():
    with tempfile.TemporaryDirectory() as directory:
        registry = os.path.join(directory, "analogy.json")
        ledger = os.path.join(directory, "confidence.jsonl")
        depth_file = os.path.join(directory, "depth.json")

        record = analogy.add_transfer(
            "gardening teaches coding patience", "gardening", "coding",
            source="fixture", path=registry)
        lines = analogy.check_text(
            "as gardening -> coding shows, patience transfers",
            path=registry)
        joined = " ".join(lines)
        check("unmapped transfer stays labelled in check output",
              record["state"] == "METAPHOR-UNTESTED"
              and "metaphor, untested" in joined, joined)

        partial = analogy.map_transfer(
            record["id"], {"correspondences": "seed ~ module"},
            path=registry)
        check("partial mapping does not flip the record",
              partial["state"] == "METAPHOR-UNTESTED",
              partial["state"])

        mapped = analogy.map_transfer(
            record["id"],
            {"correspondences": "seed ~ module, season ~ release",
             "relations": "growth depends on tending, in both",
             "dropped": "soil, weather, literal sunlight",
             "causal": "iterative tending must cause the growth"},
            path=registry)
        lines = analogy.check_text(
            "gardening -> coding, with the mapping on file",
            path=registry)
        check("four-field mapping flips the record to MAPPED",
              mapped["state"] == "MAPPED"
              and any(line.startswith("MAPPED") for line in lines),
              "; ".join(lines))

        lines = analogy.check_text("alchemy -> chemistry proves it",
                                   path=registry)
        check("absent transfer is reported as untested",
              any("not in the registry" in line
                  and "metaphor, untested" in line for line in lines),
              "; ".join(lines))

        analogy.log_confidence("thumbnails", 80, "fixture basis",
                               path=ledger)
        analogy.log_confidence("thumbnails", 60, "fixture basis",
                               path=ledger)
        analogy.log_score("thumbnails", "hit", path=ledger)
        analogy.log_score("thumbnails", "miss", path=ledger)
        stats = analogy.calibration(path=ledger)["thumbnails"]
        check("calibration math on planted hits/misses",
              stats["mean_stated"] == 70.0
              and stats["hit_rate"] == 0.5 and stats["gap"] == 20.0,
              json.dumps(stats))

        records = analogy.read_confidence(path=ledger)
        chained = (records[0]["prev"] == analogy.GENESIS
                   and records[1]["prev"] == records[0]["hash"])
        check("confidence ledger is chained in house style",
              chained, f"{len(records)} entries, links intact")

        analogy.register_depth("gardening", self_rating=95,
                               path=depth_file)
        is_depth, message = analogy.depth_verdict("gardening",
                                                  path=depth_file)
        check("depth refused on self-rating alone",
              not is_depth and "self-rating" in message, message)

        artefact = os.path.join(directory, "built_thing.py")
        suite = os.path.join(directory, "external_suite.py")
        with open(artefact, "w", encoding="utf-8") as handle:
            handle.write("# production artefact fixture\n")
        with open(suite, "w", encoding="utf-8") as handle:
            handle.write("# external test fixture\n")
        analogy.register_depth("coding", artefact=artefact,
                               external_test=suite, path=depth_file)
        is_depth, message = analogy.depth_verdict("coding",
                                                  path=depth_file)
        check("depth granted on artefact + test both verified",
              is_depth, message)

        ghost = os.path.join(directory, "never-built.py")
        analogy.register_depth("alchemy", artefact=ghost,
                               external_test=suite, path=depth_file)
        is_depth, message = analogy.depth_verdict("alchemy",
                                                  path=depth_file)
        check("depth refused when the artefact file does not exist",
              not is_depth and "does not exist" in message
              and "production artefact" in message, message)

    total = 9
    print(f"analogy: {total - len(failures)}/{total} checks passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
