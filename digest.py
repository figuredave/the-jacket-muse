#!/usr/bin/env python3
"""THE DIGEST — morning-summary skeleton writer (built 2026-12-25,
David's order: "Research helpers and create helpers for you").

Pattern stolen from real operations practice: a log digest compresses
a day of machine noise into the few lines a human must actually read,
with repeats counted instead of repeated. The morning summary is
written from the day memory file; this helper pre-digests that file
in the sandbox (David's token rule: filter with a script, read the
compact result) into its skeleton — escalations first, then patrol
barks DEDUPED with their repeat counts, then what stands open, then
what finished.

Why it exists in this city: patrol noise is a named wound — on
2026-12-25 the Rabbit re-logged the same three pace barks at 18:49,
20:19 and 21:19, and the day file carried all nine lines into the
summary. Nine lines, three facts. The digest prints three lines
with x3 on them. The Crow is not duplicated: the Crow reads live
gate state at dawn; the Digest reads the day's accumulated record.
Different source, different job.

Classification is first-match, in this order: ESCALATION (a medic
escalation or an ESCALATE line), BARK (any line carrying a bark),
OPEN (QUEUED / HELD / OWED / AWAITING / BLOCKED), DONE (a checkmark
or the words DONE / COMPLETE). The digest never edits the day file;
it reads and reports, like every patrol.

Usage:
  digest.py [day-file]   (default: today's file in ~/memory,
                          America/New_York)
Exit codes: 0 = digested, 2 = NOT-RUN (no readable day file).
"""
import os, re, sys
from datetime import datetime
from zoneinfo import ZoneInfo

ESCALATION_MARKERS = ("[medic-escalation]", "ESCALATE")
OPEN_MARKERS = ("QUEUED", "HELD", "OWED", "AWAITING", "BLOCKED")
DONE_MARKERS = ("✅", "DONE", "COMPLETE")
TIME_NOISE = re.compile(
    r"\b\d{1,2}:\d\d\b|\b\d{4}-\d\d-\d\d\b|\[[a-z]+\|[a-z]+\]\s*")


def classify(line):
    if any(marker in line for marker in ESCALATION_MARKERS):
        return "escalation"
    if "bark" in line.lower():
        return "bark"
    if any(marker in line for marker in OPEN_MARKERS):
        return "open"
    if any(marker in line for marker in DONE_MARKERS):
        return "done"
    return None


def normalized(line):
    text = line.strip().lstrip("- ").strip()
    text = TIME_NOISE.sub("", text)
    return re.sub(r"\s+", " ", text).strip().lower()


def digest_lines(lines):
    sections = {"escalation": {}, "bark": {}, "open": {}, "done": {}}
    totals = {"escalation": 0, "bark": 0, "open": 0, "done": 0}
    for line_number, line in enumerate(lines, 1):
        kind = classify(line)
        if kind is None:
            continue
        totals[kind] += 1
        key = normalized(line)
        bucket = sections[kind]
        if key in bucket:
            bucket[key]["count"] += 1
        else:
            bucket[key] = {"count": 1, "line": line_number,
                           "text": line.strip()[:170]}
    return sections, totals


def print_section(title, bucket, total):
    unique = len(bucket)
    print(f"{title}: {unique} unique / {total} line(s)")
    for item in bucket.values():
        repeat = f" x{item['count']}" if item["count"] > 1 else ""
        print(f"  - (line {item['line']}{repeat}) {item['text']}")


def default_day_file():
    today = datetime.now(ZoneInfo("America/New_York")).date().isoformat()
    return os.path.expanduser(f"~/memory/{today}.md")


def run_digest(arguments):
    path = arguments[0] if arguments else default_day_file()
    if not os.path.isfile(path):
        print(f"NOT-RUN: no day file at {path}")
        return 2
    with open(path, encoding="utf-8") as handle:
        lines = handle.read().splitlines()
    sections, totals = digest_lines(lines)
    print(f"DIGEST of {os.path.basename(path)} — {len(lines)} lines")
    print_section("ESCALATIONS", sections["escalation"], totals["escalation"])
    print_section("BARKS", sections["bark"], totals["bark"])
    print_section("OPEN", sections["open"], totals["open"])
    print_section("DONE", sections["done"], totals["done"])
    return 0


def main():
    return run_digest(sys.argv[1:])


if __name__ == "__main__":
    sys.exit(main())
