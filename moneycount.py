#!/usr/bin/env python3
"""THE MONEY COUNTER — the proper counter for the @figuredave money
leaderboard and lump sum (David's ruling, Words Hunt item 7, 2026-12-26:
"Figure it out, let's go get it done").

--- THE RULES, IN CODE (source: ~/memory/topics/figuredave-blank-ai-and-money.md
and ~/memory/topics/figuredave-rules.md) ---
  * AI Yes = $0. Always, no exceptions, even if the figure is physical and
    even if a value was recorded for the video. AI-tagged videos are excluded
    entirely from the leaderboard and the lump sum.
  * Duplicates counted once: two videos of the same figure contribute the
    figure's value a single time; the extra videos show as collapsed.
  * Only verified_real records carry value — the gatekeeper standard,
    mirrored exactly from gate.py: desc_check == "clean" AND
    studio_ai == "No", both read at the original source. Anything else
    (provisional, held blank-AI, AI) carries nothing.
  * A value exists only where one is recorded in the valuations registry
    (money-values.json) against a specific video ID with its source. A
    verified_real figure with no recorded value counts as
    $0 RECORDED-AS-UNVALUED and is named as such — never estimated, never
    filled in from a price range.
  * INTERNAL ONLY: this program computes. The scoreboard is shown only when
    David asks (his standing rule); nothing here posts or publishes a total.

DEDUPE KEY — stated honestly: the gate registry carries no figure/variant ID,
only a per-video "name". The dedupe key is therefore the normalized gate name
(case-folded, whitespace-collapsed). Its limits: (1) most registry records
have an empty name, and a few carry the placeholder "shift47" — those records
CANNOT be deduped by name, so each counts as its own figure keyed by video
ID, and a duplicate hiding among them would be counted twice until the
registry names it; (2) two different variants sharing one exact name would
collapse into one. The key is only as good as the registry's names, and the
report says how many records were undedupable.

Usage:
  moneycount.py [--gate PATH] [--values PATH] [--json]
Defaults: gate.json and money-values.json beside this file.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_GATE = os.path.join(HERE, "gate.json")
DEFAULT_VALUES = os.path.join(HERE, "money-values.json")
PLACEHOLDER_NAMES = {"", "shift47"}


def video_status(video):
    """Mirror of gate.py status(): the same readings, the same verdicts."""
    if video.get("studio_ai") == "Yes" or video.get("desc_check") == "ai_marked":
        return "ai_out"
    if video.get("studio_ai") == "blank":
        return "held_blank_ai"
    if video.get("studio_ai") == "No" and video.get("desc_check") == "clean":
        return "verified_real"
    return "provisional"


def figure_key(video_id, video):
    """Dedupe key: normalized registry name, or the video ID itself when the
    registry name is missing or a placeholder (undedupable record)."""
    name = " ".join(str(video.get("name") or "").split()).casefold()
    if name in PLACEHOLDER_NAMES:
        return "video:" + video_id, False
    return "name:" + name, True


def recorded_value(values, video_id):
    """The recorded point value for one video, or None when unvalued."""
    entry = values.get(video_id)
    if entry is None:
        return None
    return float(entry["value"])


def count_money(gate_state, values_state):
    """Apply the money rules to a gate registry + valuations registry and
    return the full result: lump sum, leaderboard, exclusion counts."""
    values = values_state.get("values", {})
    groups = {}
    counts = {"videos": 0, "verified_real": 0, "ai_excluded": 0,
              "held_blank_ai": 0, "provisional": 0, "duplicates_collapsed": 0,
              "unvalued": 0, "undedupable": 0}
    for video_id in sorted(gate_state.get("videos", {})):
        video = gate_state["videos"][video_id]
        counts["videos"] += 1
        status = video_status(video)
        if status == "ai_out":
            counts["ai_excluded"] += 1
            continue
        if status != "verified_real":
            counts[status] += 1
            continue
        counts["verified_real"] += 1
        key, dedupable = figure_key(video_id, video)
        if not dedupable:
            counts["undedupable"] += 1
        groups.setdefault(key, []).append(video_id)
    leaderboard = build_leaderboard(groups, gate_state, values, counts)
    total = round(sum(row["value"] for row in leaderboard), 2)
    return {"lump_sum": total, "leaderboard": leaderboard, "counts": counts,
            "ranges_on_record_not_counted":
                values_state.get("recorded_ranges", [])}


def build_leaderboard(groups, gate_state, values, counts):
    """One row per unique figure: the first video (by ID order) carries the
    recorded value; the rest collapse into it as duplicates."""
    rows = []
    for key in sorted(groups):
        members = groups[key]
        lead_id = members[0]
        collapsed = members[1:]
        counts["duplicates_collapsed"] += len(collapsed)
        amount = recorded_value(values, lead_id)
        if amount is None:
            amount = best_member_value(values, members)
        if amount is None:
            counts["unvalued"] += 1
        rows.append({"figure": gate_state["videos"][lead_id].get("name") or lead_id,
                     "video": lead_id,
                     "value": amount if amount is not None else 0.0,
                     "valued": amount is not None,
                     "collapsed_duplicates": collapsed})
    rows.sort(key=lambda row: (-row["value"], row["figure"]))
    return rows


def best_member_value(values, members):
    """A duplicate group is valued if ANY member video carries the recorded
    value (the value belongs to the figure, counted once)."""
    for member in members:
        amount = recorded_value(values, member)
        if amount is not None:
            return amount
    return None


def format_report(result):
    counts = result["counts"]
    lines = ["THE MONEY COUNTER — internal only, shown when David asks",
             f"LUMP SUM (verified real, unique figures, AI = $0): "
             f"${result['lump_sum']:,.2f}",
             "",
             "LEADERBOARD (verified value, duplicates collapsed):"]
    for row in result["leaderboard"]:
        if not row["valued"]:
            continue
        extra = ""
        if row["collapsed_duplicates"]:
            extra = ("  (duplicates collapsed: "
                     + ", ".join(row["collapsed_duplicates"]) + ")")
        lines.append(f"  ${row['value']:>10,.2f}  {row['figure']} "
                     f"[{row['video']}]" + extra)
    unvalued = [row for row in result["leaderboard"] if not row["valued"]]
    if unvalued:
        lines.append("")
        lines.append("RECORDED-AS-UNVALUED ($0 — no value on record, "
                     "never estimated):")
        for row in unvalued:
            lines.append(f"  $0  {row['figure']} [{row['video']}]")
    lines.append("")
    lines.append("COUNTS: "
                 f"videos={counts['videos']} "
                 f"verified_real={counts['verified_real']} "
                 f"ai_excluded={counts['ai_excluded']} "
                 f"held_blank_ai={counts['held_blank_ai']} "
                 f"provisional={counts['provisional']} "
                 f"duplicates_collapsed={counts['duplicates_collapsed']} "
                 f"unvalued={counts['unvalued']} "
                 f"undedupable_by_name={counts['undedupable']}")
    if result["ranges_on_record_not_counted"]:
        lines.append(f"Price ranges on record but NOT counted "
                     f"(no single verified value): "
                     f"{len(result['ranges_on_record_not_counted'])} "
                     f"— see money-values.json recorded_ranges.")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="The Money Counter")
    parser.add_argument("--gate", default=DEFAULT_GATE)
    parser.add_argument("--values", default=DEFAULT_VALUES)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    gate_state = json.load(open(args.gate, encoding="utf-8"))
    values_state = json.load(open(args.values, encoding="utf-8"))
    result = count_money(gate_state, values_state)
    if args.json:
        print(json.dumps(result, indent=1, sort_keys=True))
    else:
        print(format_report(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
