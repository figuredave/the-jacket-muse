#!/usr/bin/env python3
"""Tests for THE MONEY COUNTER (moneycount.py) on fixture registries.

Proves the rules David set:
  * AI Yes = $0 — even when a value was recorded for the AI video.
  * A duplicate video of the same figure is counted ONCE, shown collapsed.
  * A verified_real figure with no recorded value is $0
    RECORDED-AS-UNVALUED — named, never estimated.
  * Only verified_real records carry value (provisional and blank-AI
    holds carry nothing, even with a recorded value).
  * Totals arithmetic: lump sum = sum of the leaderboard's valued rows.

Run: python3 moneycount_test.py  (exit 0 = all pass)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import moneycount


def fixture_gate():
    return {"videos": {
        "vidRealOne": {"name": "Bloodaxe Spawn", "desc_check": "clean",
                       "studio_ai": "No", "posted": []},
        "vidRealDup": {"name": "Bloodaxe Spawn", "desc_check": "clean",
                       "studio_ai": "No", "posted": []},
        "vidAiYes": {"name": "Graveyard Skeletons", "desc_check": "clean",
                     "studio_ai": "Yes", "posted": []},
        "vidAiDesc": {"name": "Marked Description", "desc_check": "ai_marked",
                      "studio_ai": "No", "posted": []},
        "vidUnvalued": {"name": "Orko", "desc_check": "clean",
                        "studio_ai": "No", "posted": []},
        "vidProvisional": {"name": "Unfinished Check", "desc_check": None,
                           "studio_ai": "No", "posted": []},
        "vidBlankHold": {"name": "Paploo", "desc_check": "clean",
                         "studio_ai": "blank", "posted": []},
        "vidSecond": {"name": "Jigsaw", "desc_check": "clean",
                      "studio_ai": "No", "posted": []},
    }, "venues": {}}


def fixture_values():
    return {"values": {
        "vidRealOne": {"value": 100.0, "source": "fixture",
                       "recorded": "2026-12-26"},
        "vidAiYes": {"value": 500.0, "source": "fixture",
                     "recorded": "2026-12-26"},
        "vidProvisional": {"value": 700.0, "source": "fixture",
                           "recorded": "2026-12-26"},
        "vidSecond": {"value": 64.0, "source": "fixture",
                      "recorded": "2026-12-26"},
    }, "recorded_ranges": []}


def run_tests():
    failures = []

    def check(label, actual, expected):
        if actual != expected:
            failures.append(f"{label}: got {actual!r}, want {expected!r}")

    result = moneycount.count_money(fixture_gate(), fixture_values())
    counts = result["counts"]
    board = {row["video"]: row for row in result["leaderboard"]}

    check("ai with recorded value still excluded", counts["ai_excluded"], 2)
    check("ai value never reaches the board", "vidAiYes" in board, False)
    check("duplicate counted once", counts["duplicates_collapsed"], 1)
    check("duplicate collapsed into lead row",
          board["vidRealDup"]["collapsed_duplicates"], ["vidRealOne"])
    check("duplicate not its own row", "vidRealOne" in board, False)
    check("group valued from any member video",
          board["vidRealDup"]["value"], 100.0)
    check("unvalued counted as unvalued", counts["unvalued"], 1)
    check("unvalued row carries zero", board["vidUnvalued"]["value"], 0.0)
    check("unvalued row flagged unvalued", board["vidUnvalued"]["valued"], False)
    check("provisional carries nothing", "vidProvisional" in board, False)
    check("provisional counted apart", counts["provisional"], 1)
    check("blank hold carries nothing", "vidBlankHold" in board, False)
    check("blank hold counted apart", counts["held_blank_ai"], 1)
    check("verified_real count", counts["verified_real"], 4)
    check("lump sum arithmetic", result["lump_sum"], 164.0)
    board_total = round(sum(row["value"] for row in result["leaderboard"]), 2)
    check("lump sum equals leaderboard sum", result["lump_sum"], board_total)
    report = moneycount.format_report(result)
    check("unvalued named in report", "RECORDED-AS-UNVALUED" in report, True)
    check("unvalued figure named in report", "Orko" in report, True)

    empty = moneycount.count_money({"videos": {}}, {"values": {}})
    check("empty registry totals zero", empty["lump_sum"], 0.0)

    if failures:
        print("FAIL moneycount_test:")
        for failure in failures:
            print("  -", failure)
        return 1
    print("PASS moneycount_test: AI=$0, duplicates once, unvalued named "
          "not estimated, provisional/blank carry nothing, totals add up")
    return 0


if __name__ == "__main__":
    sys.exit(run_tests())
