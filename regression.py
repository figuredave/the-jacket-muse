#!/usr/bin/env python3
"""REGRESSION-FROM-FAILURE (patterns.md, agent-fields annex, 2026-12-25:
"every production failure becomes a permanent regression case. The diary
is the failure log; its firing classes belong in the test suites").

`build` reads the exit-handover diary's FIRING entries, extracts one
regression case per firing {class, source citation, the check that would
have caught it} and writes regression-cases.json. The check is a NAMED
citizen only when a keyword-matched citizen file actually exists on disk
at build time; otherwise the case reads NOT-RUN — no checker is invented.
`run` reports per-class coverage from the cases file: which firing
classes have a live checker, which do not. Generated cases are data;
this runner never fabricates a pass — coverage means a checker EXISTS,
not that it passed.

Run: regression.py build [--diary PATH]
     regression.py run
Exit: 0 done, 1 gaps (uncovered classes on run), 2 NOT-RUN / usage.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DIARY = os.environ.get("REGRESSION_DIARY",
                       os.path.expanduser("~/workspace/exit-handover.md"))
CASES = os.environ.get("REGRESSION_CASES",
                       os.path.join(HERE, "regression-cases.json"))
CHECKER_MAP = [
    (("bare caption", "hashtag"), "captioncheck.py"),
    (("species", "identification"), None),
    (("duplicate", "twice", "double post"), "dog.py"),
    (("restart order", "handover skipped"), "chapter.py"),
    (("unlabeled", "ai disclosure", "disclosure"), "gate.py"),
    (("silent", "music"), "musiclog.py"),
    (("ai tainted", "ai on reddit", "kaiju"), "gate.py"),
    (("venue", "banned", "spam rule"), "gate.py"),
    (("verified real", "studio ai"), "gate.py"),
    (("proof", "screenshot"), "screen.py"),
]


def checker_for(title):
    lowered = title.lower().replace("-", " ")
    for keywords, citizen in CHECKER_MAP:
        if any(word in lowered for word in keywords):
            if citizen and os.path.isfile(os.path.join(HERE, citizen)):
                return citizen
            return "NOT-RUN"
    return "NOT-RUN"


def extract_cases(diary_path):
    with open(diary_path, encoding="utf-8", errors="ignore") as handle:
        text = handle.read()
    cases = []
    pattern = re.compile(r"^## FIRING #(\d+)\s*—\s*(.+)$", re.M)
    for match in pattern.finditer(text):
        parts = [part.strip() for part in match.group(2).split("—")]
        named = [part for part in parts
                 if not re.match(r"^\d{4}-\d{2}-\d{2}", part)]
        title = " — ".join(named).rstrip("#").strip()
        cases.append({
            "firing": int(match.group(1)),
            "class": title,
            "source": f"exit-handover.md FIRING #{match.group(1)}",
            "check": checker_for(title),
        })
    return cases


def cmd_build(args):
    diary_path = DIARY
    if "--diary" in args:
        diary_path = args[args.index("--diary") + 1]
    if not os.path.isfile(diary_path):
        print(f"NOT-RUN: diary not found at {diary_path}")
        return 2
    cases = extract_cases(diary_path)
    payload = {"source": diary_path, "cases": cases}
    with open(CASES, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=1)
    covered = sum(1 for entry in cases if entry["check"] != "NOT-RUN")
    print(f"BUILT {len(cases)} regression case(s) -> {CASES} "
          f"({covered} with a named live checker, "
          f"{len(cases) - covered} NOT-RUN)")
    return 0


def cmd_run(args):
    if not os.path.isfile(CASES):
        print("NOT-RUN: no regression-cases.json — run build first")
        return 2
    with open(CASES, encoding="utf-8") as handle:
        payload = json.load(handle)
    gaps = 0
    for entry in payload["cases"]:
        if entry["check"] == "NOT-RUN":
            gaps += 1
            print(f"FIRING #{entry['firing']:<3} NOT-RUN — no live "
                  f"checker named for: {entry['class']}")
        else:
            live = os.path.isfile(os.path.join(HERE, entry["check"]))
            state = "LIVE" if live else "MISSING-FILE"
            if not live:
                gaps += 1
            print(f"FIRING #{entry['firing']:<3} {state:<7} checker "
                  f"{entry['check']} — {entry['class']}")
    total = len(payload["cases"])
    print(f"COVERAGE: {total - gaps}/{total} firing classes have a "
          "live checker on disk")
    return 1 if gaps else 0


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 2
    if args[0] == "build":
        return cmd_build(args[1:])
    if args[0] == "run":
        return cmd_run(args[1:])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
