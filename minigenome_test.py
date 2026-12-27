#!/usr/bin/env python3
"""MINIGENOME TEST — proves the knockout classes on a fixture stack."""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import minigenome

FAILS = []


def check(label, cond):
    print(("PASS " if cond else "FAIL ") + label)
    if not cond:
        FAILS.append(label)


def entry(rested_on_by, rests_on=None, unbased=False, layer=0):
    return {"code": "x", "file": "x.py", "layer": layer, "name": "x",
            "registers": [], "rested_on_by": rested_on_by,
            "rests_on": rests_on or [], "unbased": unbased}


def main():
    entries = {
        "base": entry(["a", "b", "c", "base_test"]),
        "mid": entry(["a"]),
        "leaf": entry([]),
        "proof": entry(["mid"]),
        "proof_test": entry([]),
        "ghost": entry(["a", "b", "c", "d"], unbased=True),
        "a": entry([], rests_on=["base", "mid", "ghost"]),
        "b": entry([], rests_on=["base"]),
        "c": entry([], rests_on=["base"]),
        "d": entry([], rests_on=["ghost"]),
        "base_test": entry([], rests_on=["base"]),
    }
    with tempfile.NamedTemporaryFile("w", suffix=".json",
                                     delete=False) as f:
        json.dump({"entries": entries}, f)
        path = f.name
    read = minigenome.genome_read(path)
    rows = read["rows"]
    check("essential at three working dependents",
          rows["base"]["class"] == "ESSENTIAL")
    check("test dependents counted apart",
          rows["base"]["test_dependents"] == 1
          and rows["base"]["working_dependents"] == 3)
    check("quasi at one working dependent",
          rows["mid"]["class"] == "QUASI-ESSENTIAL")
    check("nonessential at zero dependents",
          rows["leaf"]["class"] == "NONESSENTIAL")
    check("test citizen classes as environment",
          rows["proof_test"]["class"] == "ENVIRONMENT")
    check("unbased claims no class", rows["ghost"]["class"] == "UNKNOWN")
    check("genome holds essential plus quasi only",
          read["genome_size"] == 3)
    check("genome head names the most rested on first",
          read["genome_head"][0]["name"] == "base")
    check("edge share counts edges landing on the genome",
          read["genome_share_of_edges"] == round(5 / 7, 3))
    check("the recipient warning stands", "not a cell" in read["warning"])
    print("FAILURES:", len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
