#!/usr/bin/env python3
"""TRAIT SEAT — traitseat.py (working name, David's naming act
governs). Built 2026-12-26 out of the inside-AI extraction
(inside-ai-extraction-2026-12-26.md), David's order 23:07 EST:
science found things inside AI that nobody put there;
research it and get code out of it.

THE SCIENCE IT STANDS ON, sources named:
- Persona vectors (Chen, Arditi, Sleight, Evans, Lindsey,
  Anthropic Fellows Program, arXiv 2507.21509, July 2025):
  a trait like sycophancy exists as a direction inside the
  model, measurable before the trait shows in any output,
  and training data can be flagged for the trait shift it
  will cause before training runs. Trait inside and trait
  expressed are two different readings.
- Auditing language models for hidden objectives (Marks,
  Treutlein et al., Anthropic, arXiv 2503.10965, March
  2025): in the blind auditing game, the one team with
  API-only access, outputs only, failed to find the hidden
  objective in 70+ researcher hours; the three teams with
  internal access found it. Reading outputs alone is the
  weak instrument.
- Subliminal learning (Cloud, Le et al., Anthropic Fellows
  / Nature 2026, s41586-026-10319-8): a trait can ride in
  outputs whose visible content carries no trace of it.
  What a thing's outputs show and what is actually seated
  in it can come apart in both directions.

THE ESTATE FRAME: a citizen has exactly two places a trait
can live. Its CODE: the .py source, the rules and strings
and logic its author wrote. And its OUTPUTS: the registers,
logs and findings files it writes as it works. A trait can
sit in the code and never fire, fire in the outputs with
nothing in the code that names it (the misread ward's whole
finding), sit in both, or be absent. traitseat takes a
citizen and a trait, the trait given as marker patterns,
and reads both seats. It books one of four verdicts:
IN CODE ONLY, IN OUTPUT ONLY, IN BOTH, ABSENT. A citizen
that cannot be found books UNREAD, never a guess.

The markers are the caller's trait definition, the same
way the persona vector pipeline starts from a natural
language trait description. traitseat does not invent the
trait; it seats the trait it is handed, and every verdict
carries its evidence lines so the reading can be checked.

VERBS:
  seat <stem> <trait> <marker> [marker ...] [--home DIR]
      read both seats of citizen <stem>, book the verdict
      in traitseat.json, print it with its evidence.
  list [--home DIR]
      print the booked readings.
--- NOTES ---
WHAT: The Trait Seat — reads whether a personality trait stands in a line's code, in its outputs only, in both, or absent: the inside reading of a trait, taken before behavior is judged.
HOW IT HELPS: A trait claimed in words but standing in no code is caught as output-only instead of being trusted on the saying.
WHAT IT IS FOR: The instrument the seat read and the jacket doctor's blank check run on; it keeps "the personality is in there" a measurement, not a saying.
--- END NOTES ---
"""

import json
import os
import re
import sys
from pathlib import Path

HOME = Path(os.environ.get("TRAITSEAT_HOME", Path(__file__).parent))
REGISTER_NAME = "traitseat.json"
MAX_EVIDENCE = 3


def _home(argv):
    if "--home" in argv:
        i = argv.index("--home")
        return Path(argv[i + 1]), argv[:i] + argv[i + 2:]
    return HOME, argv


def _load_register(home):
    p = home / REGISTER_NAME
    if p.exists():
        try:
            return json.loads(p.read_text())
        except Exception:
            return {"readings": []}
    return {"readings": []}


def _save_register(home, reg):
    (home / REGISTER_NAME).write_text(json.dumps(reg, indent=1))


def code_files(home, stem):
    """The citizen's own code: <stem>.py only. Its suite is
    not its code; the suite tests the trait, it does not
    seat it."""
    p = home / (stem + ".py")
    return [p] if p.exists() else []


def output_files(home, stem):
    """The citizen's outputs: the data files it writes as it
    works, named for it. Excludes its code, its suite, and
    this register."""
    out = []
    for p in sorted(home.iterdir()):
        if not p.is_file():
            continue
        name = p.name
        if name == REGISTER_NAME:
            continue
        if not (name.startswith(stem + ".") or name.startswith(stem + "-")
                or name.startswith(stem + "_")):
            continue
        if name.endswith(".py"):
            continue
        if p.suffix not in (".json", ".jsonl", ".md", ".txt"):
            continue
        out.append(p)
    return out


def _scan(files, patterns):
    hits = 0
    evidence = []
    for p in files:
        try:
            lines = p.read_text(errors="replace").splitlines()
        except Exception:
            continue
        for n, line in enumerate(lines, 1):
            for pat in patterns:
                if pat.search(line):
                    hits += 1
                    if len(evidence) < MAX_EVIDENCE:
                        evidence.append(
                            "%s:%d: %s" % (p.name, n, line.strip()[:120]))
                    break
    return hits, evidence


def seat(home, stem, trait, markers):
    patterns = [re.compile(m, re.IGNORECASE) for m in markers]
    cfiles = code_files(home, stem)
    if not cfiles:
        return {"citizen": stem, "trait": trait, "verdict": "UNREAD",
                "reason": "no code file %s.py in %s" % (stem, home),
                "code_hits": 0, "output_hits": 0,
                "code_evidence": [], "output_evidence": []}
    ofiles = output_files(home, stem)
    ch, cev = _scan(cfiles, patterns)
    oh, oev = _scan(ofiles, patterns)
    if ch and oh:
        verdict = "IN BOTH"
    elif ch:
        verdict = "IN CODE ONLY"
    elif oh:
        verdict = "IN OUTPUT ONLY"
    else:
        verdict = "ABSENT"
    return {"citizen": stem, "trait": trait, "verdict": verdict,
            "markers": markers,
            "code_files": [p.name for p in cfiles],
            "output_files": [p.name for p in ofiles],
            "code_hits": ch, "output_hits": oh,
            "code_evidence": cev, "output_evidence": oev}


def main(argv):
    home, argv = _home(argv)
    if not argv:
        print("NOT-RUN: usage - seat <stem> <trait> <marker...> | list")
        return 2
    verb = argv[0]
    if verb == "list":
        reg = _load_register(home)
        for r in reg["readings"]:
            print("%s / %s -> %s (code %d, output %d)"
                  % (r["citizen"], r["trait"], r["verdict"],
                     r["code_hits"], r["output_hits"]))
        print("readings:", len(reg["readings"]))
        return 0
    if verb == "seat":
        if len(argv) < 4:
            print("NOT-RUN: seat needs <stem> <trait> <marker...>")
            return 2
        stem, trait, markers = argv[1], argv[2], argv[3:]
        reading = seat(home, stem, trait, markers)
        reg = _load_register(home)
        reg["readings"].append(reading)
        _save_register(home, reg)
        print("%s / %s -> %s" % (stem, trait, reading["verdict"]))
        print("code hits:", reading["code_hits"],
              " output hits:", reading["output_hits"])
        for e in reading["code_evidence"]:
            print("  code:", e)
        for e in reading["output_evidence"]:
            print("  output:", e)
        if reading["verdict"] == "UNREAD":
            print(" ", reading["reason"])
        return 0
    print("NOT-RUN: unknown verb", verb)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
