#!/usr/bin/env python3
"""CAPTIONCHECK — the Facebook caption discipline, checked
mechanically (David's rules: MEMORY.md Facebook; rules-checklist
Facebook description standard, re-verified 2026-12-19; Meta's own
guidance researched 2026-12-18). Reads a caption (file or stdin):

  - info UP FRONT: the first non-empty line is prose — not a
    hashtag, not a link
  - MAX 5 hashtags total (2 specific + up to 3 general is the
    house shape; the cap is the law)
  - NO LINKS in the post text — links ride in the first comment
  - SHORT: about 3 sentences (the checker allows 4; Meta reads
    long captions as spammy)
  - --ai: realistic AI carries its disclosure line at the TOP —
    the first line says AI before anything else
  - --against <file>: varied wording — the caption's word
    shingles are compared against a bank of earlier captions;
    a heavy overlap means the wording repeats, and repeated
    identical text is itself a Meta spam signal

Usage:
  captioncheck.py check [--ai] [--against <bank-file>] <file|->
Exit: 0 = PASS, 1 = FAIL (reasons printed), 2 = NOT-RUN / usage.
"""
import re, sys

LINK_SHAPE = re.compile(r"https?://|www\.", re.IGNORECASE)
SENTENCE_END = re.compile(r"[.!?]+(?:\s|$)")
SHINGLE = 6
OVERLAP_LIMIT = 0.35


def read_text(source):
    if source == "-":
        return sys.stdin.read()
    with open(source, encoding="utf-8") as handle:
        return handle.read()


def word_shingles(text):
    words = re.findall(r"[a-z0-9']+", text.lower())
    return {" ".join(words[start:start + SHINGLE])
            for start in range(max(0, len(words) - SHINGLE + 1))}


def check_caption(text, ai=False, bank_text=None):
    problems = []
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        return ["caption is empty"]
    first = lines[0].strip()
    if first.startswith("#"):
        problems.append("opens with a hashtag — info goes up front")
    if LINK_SHAPE.search(text):
        problems.append("carries a link in the post text — links "
                        "ride in the first comment")
    hashtags = re.findall(r"#\w+", text)
    if len(hashtags) > 5:
        problems.append(f"{len(hashtags)} hashtags — the cap is 5")
    sentences = [part for part in SENTENCE_END.split(text) if part.strip()]
    if len(sentences) > 4:
        problems.append(f"{len(sentences)} sentences — keep it short "
                        "(about 3; Meta reads long as spammy)")
    if ai and not re.search(r"\bAI\b", first):
        problems.append("realistic AI but the first line carries "
                        "no AI disclosure")
    if bank_text is not None:
        mine = word_shingles(text)
        bank = word_shingles(bank_text)
        if mine:
            shared = len(mine & bank)
            ratio = shared / len(mine)
            if ratio > OVERLAP_LIMIT:
                problems.append(
                    f"wording repeats the bank ({ratio:.0%} shingle "
                    "overlap) — vary the wording; repeated text is a "
                    "spam signal")
    return problems


def main(argv):
    flags = [arg for arg in argv if arg.startswith("--")]
    words = [arg for arg in argv if not arg.startswith("--")]
    bank_text = None
    if "--against" in flags:
        spot = argv.index("--against")
        try:
            bank_text = read_text(argv[spot + 1])
            words.remove(argv[spot + 1])
        except (IndexError, OSError) as problem:
            print(f"NOT-RUN: cannot read the bank file: {problem}")
            return 2
    if len(words) != 2 or words[0] != "check":
        print("NOT-RUN: usage — captioncheck.py check [--ai] "
              "[--against <bank-file>] <file|->")
        return 2
    try:
        text = read_text(words[1])
    except OSError as problem:
        print(f"NOT-RUN: cannot read {words[1]}: {problem}")
        return 2
    problems = check_caption(text, ai="--ai" in flags, bank_text=bank_text)
    if problems:
        print("FAIL — caption")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print("PASS — caption")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
