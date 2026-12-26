#!/usr/bin/env python3
"""CLAIM CARDS TESTS — prove the digester deals cards with true
provenance, counts its skips out loud, and calls a card STALE when
the source moves under it. Scratch files only.
Run: python3 claimcards_test.py — exit 0 only if every check passes.
"""
import json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import claimcards

failures = []


def check(label, condition, evidence):
    mark = "ok" if condition else "FAIL"
    print(f"[{mark}] {label} — {evidence}")
    if not condition:
        failures.append(label)


REPORT_TEXT = """# Findings

The gate registry held 1,359 records on 2026-12-25.
A plain sentence with nothing checkable in it at all.
According to the Stanford Encyclopedia, empathy is a sui generis act.
Fees rise to $55 on 2027-01-05 for a single filing.
"""


def write_report(directory, text):
    report_path = os.path.join(directory, "report.md")
    with open(report_path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return report_path


def run_tests():
    with tempfile.TemporaryDirectory() as directory:
        report_path = write_report(directory, REPORT_TEXT)
        cards, skipped = claimcards.extract_cards(report_path)
        check("cards dealt for marked sentences", len(cards) == 3,
              f"{len(cards)} cards")
        check("unmarked sentence skipped and counted", skipped == 1,
              f"skipped={skipped}")
        kinds = [card["kind"] for card in cards]
        check("kinds classified", kinds == ["dated", "attributed", "dated"],
              f"kinds={kinds}")
        first = cards[0]
        check("provenance carries file and line",
              first["source"] == "report.md" and first["line"] == 3,
              f"{first['source']}:{first['line']}")
        cards_path = os.path.join(directory, "cards.jsonl")
        code = claimcards.run_digest([report_path, "--out", cards_path])
        check("digest exits clean", code == 0, f"exit={code}")
        code = claimcards.run_check([cards_path, report_path])
        check("fresh cards check clean", code == 0, f"exit={code}")
        moved_path = write_report(
            directory, REPORT_TEXT.replace("1,359", "1,400"))
        code = claimcards.run_check([cards_path, moved_path])
        check("edited source makes its card stale", code == 1, f"exit={code}")
        code = claimcards.run_digest([os.path.join(directory, "gone.md")])
        check("missing report is NOT-RUN", code == 2, f"exit={code}")
        loaded = claimcards.load_cards(cards_path)
        check("cards file round-trips", len(loaded) == 3,
              f"{len(loaded)} loaded")
    if failures:
        print(f"CLAIM CARDS TESTS: {len(failures)} FAILED")
        return 1
    print("CLAIM CARDS TESTS: all passed")
    return 0


if __name__ == "__main__":
    sys.exit(run_tests())
