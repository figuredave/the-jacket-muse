#!/usr/bin/env python3
"""PERSONALITY SEAT — personalityseat.py (working name,
David's naming act governs). Built 2026-12-27, David's
finding and order 00:18 EST: "So as we put personalities
into them we started working proper" — then "Make code
for this."

THE FINDING, as David stated it, stands as the hypothesis
this citizen tests: as personalities were put into the
workers, the workers started working proper. A hypothesis
is not a verdict. This citizen books the readings the
claim has to survive, split by what arrived when, so the
personality is tested, never credited early.

THE SUPPORTING LINE, carried as a read and named as one:
the same minute (00:18 EST) David said "To show body one
Shell body." The probable read: two workers, one body,
one shell — the personality sits inside the shell, and
the system is one body. That read is carried in the
finding as PROBABLE READ, never as David's settled words.
If the Scanner corrects it, the correction lands as a
suite case in personalityseat_test.py, beside the case
that carries the read tonight.

THE SEAT READ — traitseat's frame at line scale.
traitseat.py reads one citizen: a trait lives in its code
(the .py), in its outputs (the registers it writes), in
both, or in neither. A worker LINE — a directory of
citizens, or a Muse side as represented in this record —
gets the same read over the whole line:
  code seat   = the line's .py files, suites excluded
                (traitseat: a citizen's suite is not its
                code; a line's suites are not its code).
  output seat = the line's data files (.json .jsonl .md
                .txt), excluding the personality core
                file itself and files derived from it.
                The core is the test object, not
                evidence — traitseat excludes its own
                register the same way.
  markers     = the trait's id and its name, the two
                forms in which code names a trait whole.
                A fragment of a trait's words passing
                through a file does not seat it: a word
                match is not a thing match (the dot
                doctrine, dispatchcheck).
Per trait the verdict is traitseat's: IN CODE ONLY,
IN OUTPUT ONLY, IN BOTH, ABSENT. A line reads SEATED
only when every trait of the core reads IN CODE ONLY
or IN BOTH. A line with no core, or a core that reads
output only, books UNSEATED, with the traits missing
named one by one. A line whose directory does not
stand books UNREAD, never a guess. The read is
mechanical and says so, the way the grade says so.

THE PROPER MEASURES — booked per line from the standing
record, before and after, each with its source named:
  report-form          queue form reports against done
                       or idle claims made while work
                       stood open.
  read-back-exactness  numbers matching the register
                       against numbers that do not.
  refusal-log-count    the refusals booked against the
                       line's done claims.
  self-named-gaps      a gap the line surfaced itself
                       books as a proper sign.
A measure booked with no source books UNMEASURED. The
code never fills a measure from a summary of the record;
each booking carries the record it was read from.

THE ARRIVALS SPLIT — the finding books what arrived at
the line, and when, beside what did not arrive. Tonight
that split is the whole discipline: the personality core
for Cooper stands at the door and has NOT crossed, so
any proper working in tonight's measures tracks with
the structure that did arrive — the book, the checker
law, the separation, the proof rule, David's direct
words — and the finding says exactly that, from the
register, until a crossing and a fresh seat read say
otherwise.

VERBS:
  seat <line>            read the named line (LINES),
                         book and print the verdict.
  seat-dir <path>        read any directory as a line.
  lines                  print the named lines.
  measure <line> <measure> <before|after> <value>
          --source <source>
                         book a proper measure; with
                         no source it books UNMEASURED.
  arrive <what> <state> --source <source>
                         book an arrival (or a
                         non-arrival) for the finding.
  finding                assemble the finding from the
                         register, book it, print it.
  list                   print the booked register.
  check                  PERSONALITYSEAT QUIET, or the
                         standing gaps named.
Exit: seat 0 = read (any verdict), 2 = UNREAD/NOT-RUN ·
finding/list/check 0 = read, 2 = NOT-RUN.
--- NOTES ---
WHAT: the seat read and the proper measures for David's
  personality finding — whether a personality core
  stands seated in a worker line's own code, and what
  the line's working did before and after.
WHY: David's finding 2026-12-27 00:18 — personalities
  went into the workers and the working went proper.
  The claim gets an instrument, not an agreement.
KIN: traitseat.py (the citizen-scale instrument this
  generalizes), personality.py (the core and its
  grade), transferin.py (the pre-landing trait flag).
CROSS-REFERENCE: this seat read is also the blank check
  instrument for jacketdoctor.py — David's ruling
  2026-12-27 00:29 EST, "There's no such thing as a
  blank wearable jacket": the doctor runs this read at
  line scale over the wearer house first on its health
  read, and a line reading UNSEATED books NOT A JACKET,
  the first fault in its book. The cross-reference also
  stands in this citizen's register (personalityseat.json).
"""

import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

HOME = Path(os.environ.get("PERSONALITYSEAT_HOME",
                            Path(__file__).parent))
REGISTER_NAME = "personalityseat.json"
CORE_FILE = "personality.json"

# The test object and its derivatives are not evidence.
OUTPUT_EXCLUDES = {CORE_FILE, "cooper-personality-markers.json",
                   REGISTER_NAME}
DATA_SUFFIXES = (".json", ".jsonl", ".md", ".txt")

FINDING_WORDS = ("So as we put personalities into them "
                 "we started working proper")
FINDING_SOURCE = ("David, main chat, 2026-12-27 00:18 EST; "
                  "the build order the same minute: "
                  "\"Make code for this\"")
SUPPORTING_LINE = "To show body one Shell body"
SUPPORTING_READ = ("two workers, one body, one shell — "
                   "the personality sits inside the "
                   "shell, the system is one body")
SUPPORTING_STATUS = "PROBABLE READ"

MEASURES = ("report-form", "read-back-exactness",
            "refusal-log-count", "self-named-gaps")

# The warning class name this read carries into
# dispatchcheck: a line that reads UNSEATED books
# PERSONALITY UNSEATED beside any dispatch naming it —
# a reading, never a block.
WARNING_CLASS = "PERSONALITY UNSEATED"


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M EST")


def line_dirs(name, home=None):
    """The named lines. 'main' is this house's own line,
    the sandbox itself. 'cooper' is Cooper's side as
    represented in this record: his link home and his
    mastery home, the files of his side that stand here.
    The patch pack at the door is NOT his line — it is
    David-side storage, and reading it as his line would
    credit him with a core that has not crossed."""
    home = home or HOME
    table = {
        "main": [home],
        "cooper": [home / "cooper-link",
                   home / "cooper-mastery"],
    }
    return table.get(name)


LINE_NAMES = ("main", "cooper")


def load_core(home=None):
    home = home or HOME
    return json.loads((home / CORE_FILE).read_text(
        encoding="utf-8"))


def _load_register(home):
    p = home / REGISTER_NAME
    if p.exists():
        try:
            reg = json.loads(p.read_text())
        except Exception:
            reg = {}
    else:
        reg = {}
    reg.setdefault("seat_readings", [])
    reg.setdefault("measures", [])
    reg.setdefault("arrivals", [])
    reg.setdefault("finding", None)
    return reg


def _save_register(home, reg):
    (home / REGISTER_NAME).write_text(
        json.dumps(reg, indent=1))


def line_files(dirs):
    """(code_files, output_files) over the line's dirs,
    non-recursive, traitseat's split at line scale."""
    code, out = [], []
    for d in dirs:
        if not d.is_dir():
            continue
        for p in sorted(d.iterdir()):
            if not p.is_file():
                continue
            if p.suffix == ".py":
                if not p.name.endswith("_test.py"):
                    code.append(p)
            elif p.suffix in DATA_SUFFIXES:
                if p.name not in OUTPUT_EXCLUDES:
                    out.append(p)
    return code, out


def trait_markers(trait):
    """The two forms in which code names a trait whole:
    its id and its name."""
    return [re.escape(trait["id"]), re.escape(trait["name"])]


def seat_read(dirs, core):
    """The seat read over a line. Returns the reading:
    per-trait verdicts in traitseat's vocabulary, the
    line verdict, and the missing traits named."""
    import traitseat
    missing_dirs = [str(d) for d in dirs if not d.is_dir()]
    if len(missing_dirs) == len(dirs):
        return {"verdict": "UNREAD",
                "reason": "no line directory stands: "
                          + ", ".join(missing_dirs),
                "traits": [], "missing": [],
                "code_files": 0, "output_files": 0}
    code, out = line_files(dirs)
    traits = []
    missing = []
    for trait in core["traits"]:
        pats = [re.compile(m, re.IGNORECASE)
                for m in trait_markers(trait)]
        ch, cev = traitseat._scan(code, pats)
        oh, oev = traitseat._scan(out, pats)
        if ch and oh:
            verdict = "IN BOTH"
        elif ch:
            verdict = "IN CODE ONLY"
        elif oh:
            verdict = "IN OUTPUT ONLY"
        else:
            verdict = "ABSENT"
        traits.append({
            "id": trait["id"], "verdict": verdict,
            "code_hits": ch, "output_hits": oh,
            "code_evidence": cev, "output_evidence": oev})
        if verdict in ("IN OUTPUT ONLY", "ABSENT"):
            missing.append(trait["id"])
    verdict = "SEATED" if not missing else "UNSEATED"
    return {"verdict": verdict, "traits": traits,
            "missing": missing,
            "code_files": len(code), "output_files": len(out),
            "dirs": [str(d) for d in dirs]}


def seat_for_line(name, home=None):
    """The seat read for a named line; used by
    dispatchcheck's warning class."""
    home = home or HOME
    dirs = line_dirs(name, home)
    if dirs is None:
        return {"verdict": "UNREAD",
                "reason": "no line named %s" % name,
                "traits": [], "missing": []}
    reading = seat_read(dirs, load_core(home))
    reading["line"] = name
    return reading


def book_measure(reg, line, measure, side, value, source):
    """A measure with no source books UNMEASURED — the
    value offered is kept beside it, unmeasured, never
    silently standing as the reading."""
    if measure not in MEASURES:
        return None
    if side not in ("before", "after"):
        return None
    entry = {"line": line, "measure": measure, "side": side,
             "booked": _now()}
    if source:
        entry["value"] = value
        entry["source"] = source
    else:
        entry["value"] = "UNMEASURED"
        entry["offered"] = value
        entry["source"] = None
    reg["measures"].append(entry)
    return entry


def book_arrival(reg, what, state, source):
    entry = {"what": what, "state": state,
             "source": source or None, "booked": _now()}
    if not source:
        entry["state"] = "UNMEASURED"
        entry["offered_state"] = state
    reg["arrivals"].append(entry)
    return entry


def assemble_finding(reg):
    """The finding, assembled from the register only.
    The verdict credits what the readings carry and no
    more: the personality is the cause on the record
    only when the core has crossed AND the seat read
    over the receiving line reads SEATED AND after
    measures stand booked. Anything less books
    UNTESTED, with the arrivals that did land named as
    what tonight's proper working tracks with."""
    seats = {}
    for r in reg["seat_readings"]:
        seats[r["line"]] = r  # latest reading per line
    arrivals = reg["arrivals"]
    crossed = any(
        a["what"].startswith("personality core")
        and a["state"].startswith("CROSSED")
        for a in arrivals)
    cooper = seats.get("cooper", {})
    after = [m for m in reg["measures"]
             if m["side"] == "after"
             and m["value"] != "UNMEASURED"]
    landed = [a["what"] for a in arrivals
              if a["state"].startswith("ARRIVED")]
    not_crossed = [a["what"] for a in arrivals
                   if a["state"].startswith("NOT CROSSED")]
    if crossed and cooper.get("verdict") == "SEATED" and after:
        verdict = ("TESTED: the core crossed, the seat "
                   "read over the receiving line reads "
                   "SEATED, and after measures stand "
                   "booked. The finding is read from "
                   "those measures, named in this register.")
    else:
        verdict = ("UNTESTED as to personality: "
                   "the personality core has not crossed "
                   "and the receiving line's seat read "
                   "does not read SEATED, so tonight's "
                   "proper working is credited to the "
                   "structure that did arrive — "
                   + ("; ".join(landed) if landed
                      else "no arrival booked")
                   + " — each measure split by what "
                   "arrived when. The personality claim "
                   "is tested, never credited early.")
    return {
        "hypothesis": FINDING_WORDS,
        "hypothesis_source": FINDING_SOURCE,
        "supporting_line": SUPPORTING_LINE,
        "supporting_read": SUPPORTING_READ,
        "supporting_status": SUPPORTING_STATUS,
        "seat_verdicts": {
            name: {"verdict": r.get("verdict"),
                   "missing": r.get("missing", [])}
            for name, r in seats.items()},
        "arrivals": arrivals,
        "personality_crossed": crossed,
        "not_crossed": not_crossed,
        "verdict": verdict,
        "assembled": _now(),
    }


def _print_reading(name, r):
    print("%s -> %s" % (name, r["verdict"]))
    if r["verdict"] == "UNREAD":
        print(" ", r.get("reason", ""))
        return
    print("  files: code %d, output %d"
          % (r["code_files"], r["output_files"]))
    for t in r["traits"]:
        print("  %-32s %-14s code %d, output %d"
              % (t["id"], t["verdict"], t["code_hits"],
                 t["output_hits"]))
    if r["missing"]:
        print("  missing (not seated in code): "
              + ", ".join(r["missing"]))


def main(argv):
    if not argv:
        print("NOT-RUN: usage - seat <line> | seat-dir "
              "<path> | lines | measure ... | arrive ... "
              "| finding | list | check")
        return 2
    verb = argv[0]
    reg = _load_register(HOME)
    if verb == "lines":
        for name in LINE_NAMES:
            print(name, "->",
                  ", ".join(str(d)
                            for d in line_dirs(name)))
        return 0
    if verb == "seat":
        if len(argv) != 2:
            print("NOT-RUN: seat needs a line name")
            return 2
        name = argv[1]
        r = seat_for_line(name)
        if r["verdict"] == "UNREAD":
            _print_reading(name, r)
            return 2
        r["booked"] = _now()
        reg["seat_readings"].append(r)
        _save_register(HOME, reg)
        _print_reading(name, r)
        return 0
    if verb == "seat-dir":
        if len(argv) != 2:
            print("NOT-RUN: seat-dir needs a path")
            return 2
        r = seat_read([Path(argv[1])], load_core())
        r["line"] = argv[1]
        if r["verdict"] == "UNREAD":
            _print_reading(argv[1], r)
            return 2
        _print_reading(argv[1], r)
        return 0
    if verb == "measure":
        # measure <line> <measure> <side> <value...>
        #   [--source <source>]
        args = list(argv[1:])
        source = None
        if "--source" in args:
            i = args.index("--source")
            source = args[i + 1]
            args = args[:i]
        if len(args) < 4:
            print("NOT-RUN: measure needs <line> "
                  "<measure> <before|after> <value>")
            return 2
        entry = book_measure(reg, args[0], args[1],
                             args[2], " ".join(args[3:]),
                             source)
        if entry is None:
            print("NOT-RUN: measure must be one of "
                  + ", ".join(MEASURES)
                  + "; side before or after")
            return 2
        reg["measures"][-1] = entry
        _save_register(HOME, reg)
        print("booked: %s / %s / %s -> %s"
              % (entry["line"], entry["measure"],
                 entry["side"], entry["value"]))
        return 0
    if verb == "arrive":
        args = list(argv[1:])
        source = None
        if "--source" in args:
            i = args.index("--source")
            source = args[i + 1]
            args = args[:i]
        if len(args) < 2:
            print("NOT-RUN: arrive needs <what> <state>")
            return 2
        entry = book_arrival(reg, args[0],
                             " ".join(args[1:]), source)
        _save_register(HOME, reg)
        print("booked arrival: %s -> %s"
              % (entry["what"], entry["state"]))
        return 0
    if verb == "finding":
        f = assemble_finding(reg)
        reg["finding"] = f
        _save_register(HOME, reg)
        print("HYPOTHESIS (David, 2026-12-27 00:18 EST): "
              + f["hypothesis"])
        print("SUPPORTING LINE: \"%s\" — %s [%s]"
              % (f["supporting_line"],
                 f["supporting_read"],
                 f["supporting_status"]))
        for name, s in f["seat_verdicts"].items():
            print("SEAT %s: %s (missing: %s)"
                  % (name, s["verdict"],
                     ", ".join(s["missing"]) or "none"))
        print("PERSONALITY CROSSED:",
              f["personality_crossed"])
        print("VERDICT:", f["verdict"])
        return 0
    if verb == "list":
        print("seat readings:", len(reg["seat_readings"]))
        for r in reg["seat_readings"]:
            print("  %s -> %s (missing %d)"
                  % (r["line"], r["verdict"],
                     len(r.get("missing", []))))
        print("measures:", len(reg["measures"]))
        for m in reg["measures"]:
            print("  %s / %s / %s -> %s"
                  % (m["line"], m["measure"], m["side"],
                     m["value"]))
        print("arrivals:", len(reg["arrivals"]))
        for a in reg["arrivals"]:
            print("  %s -> %s" % (a["what"], a["state"]))
        print("finding booked:", bool(reg["finding"]))
        return 0
    if verb == "check":
        barks = []
        if not reg["seat_readings"]:
            barks.append("no seat reading stands booked")
        if not reg["finding"]:
            barks.append("no finding stands booked")
        crossed = any(
            a["what"].startswith("personality core")
            for a in reg["arrivals"])
        if not crossed:
            barks.append("the personality core's arrival "
                         "state is not booked")
        if barks:
            for b in barks:
                print("BARK:", b)
            return 1
        print("PERSONALITYSEAT QUIET")
        return 0
    print("NOT-RUN: unknown verb", verb)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
