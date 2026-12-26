#!/usr/bin/env python3
"""THE RECONCILER — memory contradiction hunter (built 2026-12-25,
David's order: "Research helpers and create helpers for you").

Pattern stolen from real agent-memory practice: LatticeMind and
BeliefGraph both detect conflicts between stored facts and FLAG both
readings — neither silently deletes or overwrites, because the older
reading may be the true one and only a person (or a fresher source)
can rule. This helper is the read-only half of that pattern for
David's memory tree: it scans MEMORY.md, the topic files, and day
files for the same measure stated with different values, and reports
each contested measure with BOTH readings and their exact citations
(file + line + the date the reading carries).

Two classes, kept separate because they are different wounds:
  SAME-DAY CONFLICT — two readings dated the same day disagree.
    One of them is simply wrong. This is the verification-miss class.
  STALE PAIR — readings at different times disagree. Both may have
    been true when written; the older file was never updated. This
    is the frozen-count class ("800 forever" lived here).

The reconciler NEVER edits a memory file. It reports pairs; David or
Muse rules; the ruling gets written by hand, like every memory fix.

Usage:
  reconcile.py [file ...]   (default: MEMORY.md + topic files —
                             the curated files that state standing
                             facts; day files only when named)
Exit codes: 0 = no contested measures, 1 = contested pairs found,
2 = NOT-RUN (no readable input files).
"""
import glob, os, re, sys

MEASURES = [
    ("repos", r"(\d[\d,]*)\s+(?:public\s+)?repos\b"),
    ("stars", r"(\d[\d,]*)\s+stars?\b"),
    ("forks", r"(\d[\d,]*)\s+forks?\b"),
    ("zip entries", r"(\d[\d,]*)\s+entries\b"),
    ("venues", r"(\d[\d,]*)\s+venues\b"),
    ("fee (Single)", r"Single\D{0,24}?\$(\d[\d,]*)"),
    ("fee (Standard)", r"Standard\D{0,24}?\$(\d[\d,]*)"),
]
ISO_DATE = re.compile(r"\b(20\d\d-\d\d-\d\d)\b")
MONTH_DATE = re.compile(
    r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(\d{1,2})\b")
MONTH_NUMBER = {"Jan": "01", "Feb": "02", "Mar": "03", "Apr": "04",
                "May": "05", "Jun": "06", "Jul": "07", "Aug": "08",
                "Sep": "09", "Oct": "10", "Nov": "11", "Dec": "12"}
FILE_DATE = re.compile(r"(20\d\d-\d\d-\d\d)\.md$")


def reading_date(line, path):
    iso_match = ISO_DATE.search(line)
    if iso_match:
        return iso_match.group(1)
    month_match = MONTH_DATE.search(line)
    if month_match:
        month = MONTH_NUMBER[month_match.group(1)]
        return f"??-{month}-{int(month_match.group(2)):02d}"
    file_match = FILE_DATE.search(os.path.basename(path))
    if file_match:
        return file_match.group(1)
    return "undated"


def numeric_value(raw_text):
    return float(raw_text.replace(",", ""))


def display_value(value):
    return f"{value:g}"


def extract_readings(path):
    readings = []
    with open(path, encoding="utf-8") as handle:
        lines = handle.read().splitlines()
    for line_number, line in enumerate(lines, 1):
        for key, pattern in MEASURES:
            for match in re.finditer(pattern, line):
                readings.append({
                    "key": key,
                    "value": numeric_value(match.group(1)),
                    "file": os.path.basename(path),
                    "line": line_number,
                    "as_of": reading_date(line, path),
                    "text": line.strip()[:150],
                })
    return readings


def group_contested(readings):
    """A measure is contested when no single value is stated at every
    location. One line naming two values ("$65 now, $55 in January")
    is a sentence about a change, not a contradiction; two places
    that share no common value are a pair somebody must rule on."""
    by_key = {}
    for reading in readings:
        by_key.setdefault(reading["key"], []).append(reading)
    contested = {}
    for key, group in by_key.items():
        locations = {}
        for reading in group:
            spot = (reading["file"], reading["line"])
            locations.setdefault(spot, set()).add(reading["value"])
        value_sets = list(locations.values())
        shared = set.intersection(*value_sets) if value_sets else set()
        all_values = set.union(*value_sets) if value_sets else set()
        if len(all_values) > 1 and not shared:
            contested[key] = group
    return contested


def classify(group):
    by_date = {}
    for reading in group:
        if reading["as_of"] != "undated":
            by_date.setdefault(reading["as_of"], set()).add(reading["value"])
    for values in by_date.values():
        if len(values) > 1:
            return "SAME-DAY CONFLICT"
    return "STALE PAIR"


def newest_reading(group):
    dated = [item for item in group if item["as_of"] != "undated"]
    if not dated:
        return None
    return max(dated, key=lambda item: item["as_of"])


def default_files():
    """Curated files only: MEMORY.md and the topic files state standing
    facts, so a disagreement there is a wound. Day files are append-only
    event logs — numbers there legitimately change hour to hour — so
    they are scanned only when named explicitly as arguments."""
    candidates = [os.path.expanduser("~/MEMORY.md")]
    candidates += sorted(glob.glob(os.path.expanduser("~/memory/topics/*.md")))
    return [path for path in candidates if os.path.isfile(path)]


def run_scan(paths):
    readable = [path for path in paths if os.path.isfile(path)]
    if not readable:
        print("NOT-RUN: no readable memory files to reconcile")
        return 2
    readings = []
    for path in readable:
        readings.extend(extract_readings(path))
    contested = group_contested(readings)
    conflicts = 0
    for key in sorted(contested):
        group = contested[key]
        label = classify(group)
        if label == "SAME-DAY CONFLICT":
            conflicts += 1
        print(f"{label} — {key}:")
        ordered = sorted(group, key=lambda item: item["as_of"])
        for reading in ordered:
            print(f"  {display_value(reading['value'])} — "
                  f"{reading['file']}:{reading['line']} "
                  f"(as of {reading['as_of']}) — {reading['text']}")
        newest = newest_reading(group)
        if newest and label == "STALE PAIR":
            print(f"  newest reading: {display_value(newest['value'])} "
                  f"({newest['file']}:{newest['line']})")
    print(f"RECONCILER: {len(readings)} readings, "
          f"{len(contested)} contested measure(s), "
          f"{conflicts} same-day conflict(s) — pairs reported, "
          f"nothing edited")
    return 1 if contested else 0


def main():
    paths = sys.argv[1:] or default_files()
    return run_scan(paths)


if __name__ == "__main__":
    sys.exit(main())
