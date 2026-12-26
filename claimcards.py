#!/usr/bin/env python3
"""CLAIM CARDS — a research digester (built 2026-12-25, David's order:
"Research helpers and create helpers for you").

Pattern stolen from real fact-checking practice: FActScore (Min et al.,
EMNLP 2023) decomposes text into atomic facts checked one by one, and
claim-anchored provenance work (CAMS) binds every claim to the exact
source span it came from. This helper does the deterministic half of
that with the standard library alone: it reads a research report and
deals out one CARD per checkable sentence — the claim, its kind, and
its provenance (source file + line number + the verbatim sentence).

Why it exists in this city: research findings reach David as prose,
and the bear-back rule turns findings into upgrades. An upgrade built
on a claim nobody can point to is a claim without evidence. Cards make
every claim pointable, and `check` proves a card still matches the
source it was dealt from — a card whose quote no longer appears in the
source is STALE and says so, never silently wrong.

Honest limit: decomposition here is sentence-level. A compound
sentence stays one card; true atomization needs a language model.
Cards never invent a source: a sentence with no fact marker (number,
date, URL, quotation) is skipped and counted as skipped, out loud.

Usage:
  claimcards.py digest <report.md> [--out cards.jsonl]
  claimcards.py check  <cards.jsonl> <report.md>
  claimcards.py show   <cards.jsonl>
Exit codes: 0 = clean, 1 = stale cards found, 2 = NOT-RUN / usage.
"""
import json, os, re, sys

FACT_MARKER = re.compile(r"(\d|%|\$|https?://|\b(?:19|20)\d\d\b)")
DATE_MARKER = re.compile(r"\b(?:19|20)\d\d\b|\b\d{4}-\d\d-\d\d\b")
NUMBER_MARKER = re.compile(r"\d")
ATTRIBUTION_MARKER = re.compile(
    r"according to|\bet al\.|stanford encyclopedia|sep\b|"
    r"meta-analysis|experiments?\b|studies\b", re.IGNORECASE)
SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"“])")


def card_kind(sentence):
    if DATE_MARKER.search(sentence):
        return "dated"
    if NUMBER_MARKER.search(sentence):
        return "numeric"
    if ATTRIBUTION_MARKER.search(sentence) or "http" in sentence:
        return "attributed"
    return "stated"


def readable_lines(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read().splitlines()


def extract_cards(path):
    cards = []
    skipped = 0
    in_fence = False
    for line_number, raw_line in enumerate(readable_lines(path), 1):
        text = raw_line.strip()
        if text.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence or not text or text.startswith("#"):
            continue
        if text.startswith("|") or text.startswith("---"):
            continue
        text = re.sub(r"^[-*]\s+", "", text)
        for sentence in SENTENCE_SPLIT.split(text):
            sentence = sentence.strip()
            if len(sentence) < 12:
                continue
            has_marker = FACT_MARKER.search(sentence)
            has_attribution = ATTRIBUTION_MARKER.search(sentence)
            if not has_marker and not has_attribution:
                skipped += 1
                continue
            cards.append({
                "card_id": f"C{len(cards) + 1:03d}",
                "claim": sentence,
                "kind": card_kind(sentence),
                "source": os.path.basename(path),
                "line": line_number,
                "quote": sentence,
            })
    return cards, skipped


def normalized(text):
    return re.sub(r"\s+", " ", text).strip().lower()


def load_cards(path):
    cards = []
    with open(path, encoding="utf-8") as handle:
        for raw_line in handle:
            raw_line = raw_line.strip()
            if raw_line:
                cards.append(json.loads(raw_line))
    return cards


def run_digest(arguments):
    if not arguments:
        print("NOT-RUN: digest needs a report file")
        return 2
    report_path = arguments[0]
    if not os.path.isfile(report_path):
        print(f"NOT-RUN: no report at {report_path}")
        return 2
    cards, skipped = extract_cards(report_path)
    for card in cards:
        print(f"{card['card_id']} [{card['kind']}] "
              f"{card['source']}:{card['line']} — {card['claim']}")
    print(f"CLAIM CARDS: {len(cards)} card(s) dealt, "
          f"{skipped} sentence(s) skipped (no fact marker)")
    if "--out" in arguments:
        out_path = arguments[arguments.index("--out") + 1]
        with open(out_path, "w", encoding="utf-8") as handle:
            for card in cards:
                handle.write(json.dumps(card) + "\n")
        print(f"cards written to {out_path}")
    return 0


def run_check(arguments):
    if len(arguments) < 2:
        print("NOT-RUN: check needs a cards file and its source report")
        return 2
    cards_path, report_path = arguments[0], arguments[1]
    if not os.path.isfile(cards_path) or not os.path.isfile(report_path):
        print("NOT-RUN: cards or source report missing — nothing checked")
        return 2
    source_text = normalized(" ".join(readable_lines(report_path)))
    stale = []
    for card in load_cards(cards_path):
        if normalized(card["quote"]) not in source_text:
            stale.append(card)
    for card in stale:
        print(f"STALE {card['card_id']}: quote no longer in "
              f"{card['source']} — \"{card['quote'][:80]}\"")
    total = len(load_cards(cards_path))
    print(f"CLAIM CHECK: {total - len(stale)}/{total} card(s) still "
          f"match their source, {len(stale)} stale")
    return 1 if stale else 0


def run_show(arguments):
    if not arguments or not os.path.isfile(arguments[0]):
        print("NOT-RUN: no cards file to show")
        return 2
    for card in load_cards(arguments[0]):
        print(f"{card['card_id']} [{card['kind']}] "
              f"{card['source']}:{card['line']} — {card['claim']}")
    return 0


def main():
    commands = {"digest": run_digest, "check": run_check, "show": run_show}
    if len(sys.argv) < 2 or sys.argv[1] not in commands:
        print("NOT-RUN: usage — digest|check|show (see docstring)")
        return 2
    return commands[sys.argv[1]](sys.argv[2:])


if __name__ == "__main__":
    sys.exit(main())
