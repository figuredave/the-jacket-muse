#!/usr/bin/env python3
"""MINIGENOME — minigenome.py (working name; David's naming act governs)
(built 2026-12-26, inside the mini and dual jackets research pass,
David's order 23:35 EST: "mini jackets and dual jackets do more
research how they would work and how we could get more cold out
of them" — cold read as code.)

THE SHAPE, FROM THE RESEARCH: the minimal cell line (Hutchison
et al., Science 2016, JCVI-syn3.0) found its smallest living set
by knockout: classify every gene essential, quasi-essential, or
nonessential by what breaks when it is removed, across design,
build and test cycles. The first set designed from the literature
alone was not viable. The classification had to be measured, not
reasoned. This citizen runs the same measurement on the estate:
it reads codestack.json, and for every citizen it counts who
rests on it, then classes it by the knockout rule.

THE CLASSES:
  ESSENTIAL        three or more non-test citizens rest on it.
                   Remove it and working citizens are stranded.
  QUASI-ESSENTIAL  one or two non-test citizens rest on it.
                   The cell lives without it and grows sick:
                   the JCVI class that killed the first design
                   when it was left out.
  NONESSENTIAL     no non-test citizen rests on it. Leaf work,
                   the body around the genome. A mini jacket
                   does not carry it; the full jacket does.
  UNKNOWN          the stack entry is marked unbased. No class
                   is claimed on an unbased entry.
Test citizens (names ending _test) are the environment, not the
cell: they are counted as proof, never as genome, and a citizen's
test dependents are reported apart from its working dependents.

THE GENOME is the essential set plus the quasi-essential set.
The read books the genome's size, the names at its head, and the
share of all rests_on edges that land on genome members. It also
books the standing warning from the research: a genome alone is
not a cell. syn3.0 booted only inside a recipient cell with its
machinery standing. A mini jacket of genome citizens alone still
needs its environment: the registers they read and the suites
that prove them. This citizen measures; it removes nothing.
--- NOTES ---
WHAT: Minigenome — classes every citizen essential, quasi-essential, or nonessential by counting who rests on it in the code stack: the knockout read of the estate.
HOW IT HELPS: It names the smallest set the house cannot lose, so installs, repairs, and crossings protect the load-bearing organs first.
WHAT IT IS FOR: The genome read the jacket doctor's install check and the mini jacket's cut both stand on.
--- END NOTES ---
"""
import json
import os
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
STACK = os.path.join(HERE, "codestack.json")
OUT = os.path.join(HERE, "minigenome.json")
ESSENTIAL_MIN = 3


def load_stack(path=STACK):
    with open(path) as f:
        return json.load(f)["entries"]


def classify(entries):
    rows = {}
    for name, e in entries.items():
        deps = [d for d in e.get("rested_on_by", [])]
        working = [d for d in deps if not d.endswith("_test")]
        tests = [d for d in deps if d.endswith("_test")]
        if e.get("unbased"):
            cls = "UNKNOWN"
        elif name.endswith("_test"):
            cls = "ENVIRONMENT"
        elif len(working) >= ESSENTIAL_MIN:
            cls = "ESSENTIAL"
        elif len(working) >= 1:
            cls = "QUASI-ESSENTIAL"
        else:
            cls = "NONESSENTIAL"
        rows[name] = {
            "class": cls,
            "working_dependents": len(working),
            "test_dependents": len(tests),
            "layer": e.get("layer"),
            "file": e.get("file"),
        }
    return rows


def genome_read(path=STACK):
    entries = load_stack(path)
    rows = classify(entries)
    total_edges = sum(len(e.get("rests_on", [])) for e in entries.values())
    genome = {n: r for n, r in rows.items()
              if r["class"] in ("ESSENTIAL", "QUASI-ESSENTIAL")}
    genome_edges = 0
    for name, e in entries.items():
        for dep in e.get("rests_on", []):
            if dep in genome:
                genome_edges += 1
    counts = {}
    for r in rows.values():
        counts[r["class"]] = counts.get(r["class"], 0) + 1
    head = sorted(genome.items(),
                  key=lambda kv: -kv[1]["working_dependents"])[:20]
    return {
        "at": datetime.now().isoformat(timespec="seconds"),
        "source": os.path.basename(path),
        "citizens": len(entries),
        "classes": counts,
        "genome_size": len(genome),
        "genome_share_of_edges": (
            round(genome_edges / total_edges, 3) if total_edges else None),
        "genome_head": [
            {"name": n, "class": r["class"],
             "working_dependents": r["working_dependents"]}
            for n, r in head],
        "warning": ("a genome alone is not a cell: the mini set still "
                    "needs its registers and its suites standing, the "
                    "recipient environment, or it does not boot"),
        "rows": rows,
    }


def main(argv):
    if len(argv) >= 2 and argv[1] == "read":
        read = genome_read()
        with open(OUT, "w") as f:
            json.dump(read, f, indent=1)
        print("citizens:", read["citizens"])
        print("classes:", read["classes"])
        print("genome size:", read["genome_size"])
        print("genome share of edges:", read["genome_share_of_edges"])
        print("genome head:")
        for h in read["genome_head"]:
            print(" ", h["name"], h["class"], h["working_dependents"])
        return 0
    if len(argv) >= 3 and argv[1] == "of":
        read = genome_read()
        row = read["rows"].get(argv[2])
        if row is None:
            print("no stack entry under that name")
            return 1
        print(argv[2], row["class"],
              "working dependents", row["working_dependents"],
              "test dependents", row["test_dependents"])
        return 0
    print("usage: minigenome.py read | of <name>")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
