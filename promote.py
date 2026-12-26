#!/usr/bin/env python3
"""PROMOTE - the Pattern Promotion Gate + Null-First Gate (David's ruling,
2026-12-26: "Figure it out, let's go get it done"; Words Hunt items 13+14).

Two gates in one citizen, because they read the same registry:
  1. PROMOTION GATE (patterns.md:2-4): p_hat = (1+S)/(2+S+C) over weighted
     episodes. Weights: correction = 2, observed choice = 1, silent
     acceptance = 0.5, contradiction = 1 (2 if corrected). Recency decay
     x0.95/week applies to observed choices only; rules and corrections
     never decay. An explicit rule stated by David bypasses counting.
     PROMOTE to standing default:
       low stakes    : p_hat >= 0.80 AND >= 3 episodes AND C = 0
       medium stakes : p_hat >= 0.90 AND S >= 5
       high/irreversible : NEVER on pattern alone, at any score.
  2. NULL-FIRST GATE (patterns.md:73, polymath annex item 4): a NEW pattern
     must survive a null explanation, a base rate, and a hold-out check, or
     it auto-expires. Admission is enforced at read time: a pattern whose
     admission record is missing reads NOT-ADMITTED, one past its expiry
     date reads EXPIRED, and neither can promote. Patterns promoted in the
     registry before this gate existed carry a legacy admission citing
     patterns.md itself.

The forged staging draft (magnet-forge/forged_promote-to-standing-default-
low-stakes-p_check.py) only scanned text for the phrase "on pattern alone";
that scan survives here as the `scan` command with the same exit codes
(0 clean, 1 found, 2 unreadable), so the forged tests pass against this
live version too. The scoring the draft never did is the rest of this file.

Usage:
  promote.py list [--registry promote.json] [--today YYYY-MM-DD]
  promote.py score <pattern-id> [--registry ...] [--today ...]
  promote.py admit <pattern-id> --null TEXT --base-rate TEXT
                 --hold-out TEXT [--days 90] [--today ...]
  promote.py scan <text-file>
Exit: list/score/admit 0 = read or recorded, 2 = registry/pattern missing;
scan 0 = clean, 1 = forbidden phrase found, 2 = file unreadable.
"""
import argparse
import datetime
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_REGISTRY = os.path.join(HERE, "promote.json")
KIND_WEIGHTS = {
    "correction": 2.0,
    "observed": 1.0,
    "silent": 0.5,
    "recorded": 1.0,
    "contradiction": 1.0,
    "contradiction_corrected": 2.0,
}
DECAY_PER_WEEK = 0.95
FORBIDDEN = ["on pattern alone"]


def parse_day(text):
    return datetime.date.fromisoformat(text)


def episode_weight(episode, today):
    """One episode's effective weight. Only observed choices decay."""
    weight = float(episode.get("weight", KIND_WEIGHTS[episode["kind"]]))
    if episode["kind"] != "observed":
        return weight
    if not episode.get("date"):
        return weight
    age_days = (today - parse_day(episode["date"])).days
    weeks = max(0, age_days) // 7
    return weight * (DECAY_PER_WEEK ** weeks)


def score_pattern(pattern, today):
    """Return (support, contradictions, episode_count, p_hat)."""
    support = 0.0
    contradictions = 0.0
    for episode in pattern.get("episodes", []):
        weight = episode_weight(episode, today)
        if episode["kind"].startswith("contradiction"):
            contradictions += weight
        else:
            support += weight
    p_hat = (1.0 + support) / (2.0 + support + contradictions)
    return support, contradictions, len(pattern.get("episodes", [])), p_hat


def admission_status(pattern, today):
    """ADMITTED / ADMITTED-LEGACY / NOT-ADMITTED / EXPIRED, at read time."""
    admission = pattern.get("admission")
    if not admission:
        return "NOT-ADMITTED"
    if admission.get("legacy"):
        return "ADMITTED-LEGACY"
    fields = ("null_explanation", "base_rate", "hold_out")
    if any(not admission.get(field) for field in fields):
        return "NOT-ADMITTED"
    if not admission.get("expires_on"):
        return "NOT-ADMITTED"
    if parse_day(admission["expires_on"]) < today:
        return "EXPIRED"
    return "ADMITTED"


def verdict(pattern, today):
    """The promotion verdict: both gates, high stakes first, always."""
    support, contradictions, episodes, p_hat = score_pattern(pattern, today)
    if pattern["stakes"] == "high":
        return "NEVER-ON-PATTERN-ALONE"
    status = admission_status(pattern, today)
    if status in ("NOT-ADMITTED", "EXPIRED"):
        return status
    if pattern.get("explicit_rule"):
        return "PROMOTED"
    if pattern["stakes"] == "low":
        if p_hat >= 0.80 and episodes >= 3 and contradictions == 0:
            return "PROMOTED"
        return "NOT-YET"
    if p_hat >= 0.90 and support >= 5:
        return "PROMOTED"
    return "NOT-YET"


def describe(pattern, today):
    support, contradictions, episodes, p_hat = score_pattern(pattern, today)
    return ("%s %s | stakes=%s S=%.3f C=%.3f episodes=%d p_hat=%.3f "
            "admission=%s verdict=%s" % (
                pattern["id"], pattern["name"], pattern["stakes"],
                support, contradictions, episodes, p_hat,
                admission_status(pattern, today), verdict(pattern, today)))


def load_registry(path):
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def find_pattern(registry, pattern_id):
    for pattern in registry.get("patterns", []):
        if pattern["id"] == pattern_id:
            return pattern
    return None


def load_or_fail(path):
    registry = load_registry(path)
    if registry is None:
        print("NOT-RUN: registry missing: " + path)
    return registry


def fetch_or_fail(registry, pattern_id):
    pattern = find_pattern(registry, pattern_id)
    if pattern is None:
        print("NOT-RUN: no pattern with id " + pattern_id)
    return pattern


def command_list(args, today):
    registry = load_or_fail(args.registry)
    if registry is None:
        return 2
    for pattern in registry.get("patterns", []):
        print(describe(pattern, today))
    return 0


def command_one(args, today):
    """score and admit share one fetch; they split only at the action."""
    registry = load_or_fail(args.registry)
    pattern = fetch_or_fail(registry, args.pattern_id) if registry else None
    if pattern is None:
        return 2
    if args.command == "score":
        print(describe(pattern, today))
        return 0
    expires = today + datetime.timedelta(days=args.days)
    pattern["admission"] = {
        "null_explanation": args.null,
        "base_rate": args.base_rate,
        "hold_out": args.hold_out,
        "admitted_on": today.isoformat(),
        "expires_on": expires.isoformat(),
    }
    with open(args.registry, "w", encoding="utf-8") as handle:
        json.dump(registry, handle, indent=1)
        handle.write("\n")
    print("ADMITTED %s until %s" % (args.pattern_id, expires.isoformat()))
    return 0


def command_scan(args):
    """The forged checker's scan, kept: same phrase, same exit codes."""
    try:
        with open(args.text_file, encoding="utf-8", errors="replace") as handle:
            lines = handle.read().splitlines()
    except OSError:
        print("NOT-RUN: cannot read " + args.text_file)
        return 2
    hits = 0
    for number, line in enumerate(lines, 1):
        lowered = line.lower()
        for phrase in FORBIDDEN:
            if phrase in lowered:
                print("HIT line %d: %s" % (number, line.strip()[:160]))
                hits += 1
    print("CLEAN" if hits == 0 else "FOUND %d" % hits)
    return 0 if hits == 0 else 1


def main(argv=None):
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)
    for name in ("list", "score", "admit"):
        sub = subparsers.add_parser(name)
        sub.add_argument("--registry", default=DEFAULT_REGISTRY)
        sub.add_argument("--today", default=None)
        if name in ("score", "admit"):
            sub.add_argument("pattern_id")
    admit_parser = subparsers.choices["admit"]
    admit_parser.add_argument("--null", required=True)
    admit_parser.add_argument("--base-rate", required=True)
    admit_parser.add_argument("--hold-out", required=True)
    admit_parser.add_argument("--days", type=int, default=90)
    scan_parser = subparsers.add_parser("scan")
    scan_parser.add_argument("text_file")
    args = parser.parse_args(argv)
    if args.command == "scan":
        return command_scan(args)
    today = parse_day(args.today) if args.today else datetime.date.today()
    handlers = {"list": command_list, "score": command_one,
                "admit": command_one}
    return handlers[args.command](args, today)


if __name__ == "__main__":
    sys.exit(main())
