#!/usr/bin/env python3
"""TITLECHECK — the title discipline, checked mechanically
(David's rules: MEMORY.md titles/descriptions; topics/
figuredave-rules.md). A title is a claim about a video's treatment;
this checker reads the title string and flags every break it can
see without judgment:

  - the character name stands at the FRONT in quotes (the done
    signal and the search hook share the same marks)
  - Title Case (each significant word capitalized)
  - never 'unboxing'
  - no casual quotation marks beyond the front quoted name (and a
    quoted mashup play-on-name) — quotes are the done signal and
    must stay 100% reliable
  - --ai: an AI video carries its label in the TAIL (AI Custom /
    AI Concept); without --ai, an AI label in the title is a fail
    (real is never labeled AI)
  - --mashup: 'Mashup' stands in the tail where it fits the naming
    law, and the front quoted name is the combined play-on-name
  - --sandbox: the Linux sandbox naming rides in the title

Usage:
  titlecheck.py check [--ai] [--mashup] [--sandbox] "<title>"
Exit: 0 = PASS, 1 = FAIL (reasons printed), 2 = NOT-RUN / usage.
"""
import re, sys

AI_LABELS = ("AI Custom", "AI Concept")
SMALL_WORDS = {"a", "an", "the", "of", "vs", "and", "&", "in", "on",
               "with", "for", "to"}


def title_case_ok(title):
    bad = []
    words = re.findall(r"[A-Za-z][A-Za-z'’-]*", title)
    for index, word in enumerate(words):
        lowered = word.lower()
        if index > 0 and lowered in SMALL_WORDS:
            continue
        if word[0].islower():
            bad.append(word)
    return bad


def check_title(title, ai=False, mashup=False, sandbox=False):
    problems = []
    front = re.match(r'^\s*"([^"]+)"', title)
    if not front:
        problems.append("no quoted character name at the front")
    quote_count = title.count('"')
    expected_quotes = 2
    if quote_count != expected_quotes:
        problems.append(
            f"quotation marks: found {quote_count // 2} quoted span(s), "
            "the law allows exactly the front quoted name — casual "
            "quotes break the done signal")
    lowered = title.lower()
    if "unboxing" in lowered:
        problems.append("says 'unboxing' — not unboxing, ever")
    bad_case = title_case_ok(title)
    if bad_case:
        problems.append(f"not Title Case: {', '.join(bad_case)}")
    tail = title[front.end():] if front else title
    has_label = any(label in tail for label in AI_LABELS)
    if ai and not has_label:
        problems.append("AI video but no AI label in the title tail "
                        "(AI Custom / AI Concept)")
    if not ai and any(label in title for label in AI_LABELS):
        problems.append("AI label present but the video is not AI — "
                        "real is never labeled AI")
    if mashup and "mashup" not in tail.lower():
        problems.append("mashup naming: 'Mashup' missing from the tail")
    if sandbox and "linux sandbox" not in lowered:
        problems.append("Linux sandbox naming missing from the title")
    return problems


def main(argv):
    flags = {arg for arg in argv if arg.startswith("--")}
    words = [arg for arg in argv if not arg.startswith("--")]
    if not words or words[0] != "check" or len(words) < 2:
        print('NOT-RUN: usage — titlecheck.py check [--ai] [--mashup] '
              '[--sandbox] "<title>"')
        return 2
    title = " ".join(words[1:])
    problems = check_title(title, ai="--ai" in flags,
                           mashup="--mashup" in flags,
                           sandbox="--sandbox" in flags)
    if problems:
        print(f"FAIL — {title}")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print(f"PASS — {title}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
