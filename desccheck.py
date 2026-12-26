#!/usr/bin/env python3
"""DESCCHECK — the description discipline, checked mechanically
(David's rules: MEMORY.md titles/descriptions; the AI labeling
system in topics/figuredave-rules.md). Reads a description text
(file or stdin) and flags every break visible without judgment:

  - figure info at the TOP: the first non-empty line is prose,
    never a hashtag block or a link
  - hashtags live ONLY in the bottom block — a '#' above the last
    prose line is a fail
  - no links and no subscribe ask (the one allowed exception is a
    declared affiliate line: pass --affiliate)
  - --ai: the disclosure stands at the TOP (AI Custom / AI Concept
    in the first lines); without --ai, an AI label is a fail
  - --sandbox: the Linux sandbox naming rides in the text

Usage:
  desccheck.py check [--ai] [--sandbox] [--affiliate] <file|->
Exit: 0 = PASS, 1 = FAIL (reasons printed), 2 = NOT-RUN / usage.
"""
import re, sys

AI_LABELS = ("AI Custom", "AI Concept")
LINK_SHAPE = re.compile(r"https?://|www\.", re.IGNORECASE)


def read_text(source):
    if source == "-":
        return sys.stdin.read()
    with open(source, encoding="utf-8") as handle:
        return handle.read()


def check_description(text, ai=False, sandbox=False, affiliate=False):
    problems = []
    lines = [line.rstrip() for line in text.splitlines()]
    nonempty = [line for line in lines if line.strip()]
    if not nonempty:
        return ["description is empty"]
    first = nonempty[0].strip()
    if first.startswith("#"):
        problems.append("opens with hashtags — figure info goes at "
                        "the top, hashtags at the bottom")
    if LINK_SHAPE.search(first):
        problems.append("opens with a link — info first, no links")
    last_prose = -1
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            last_prose = index
    for index, line in enumerate(lines):
        if "#" in line and index < last_prose:
            problems.append(
                f"hashtag above the bottom block (line {index + 1})")
            break
    for index, line in enumerate(lines):
        if LINK_SHAPE.search(line):
            if affiliate and "affiliate" in line.lower():
                continue
            problems.append(f"link in the description (line {index + 1}) "
                            "— no links, the affiliate line excepted")
            break
    if "subscribe" in text.lower():
        problems.append("carries a subscribe ask — never")
    head = "\n".join(nonempty[:3])
    has_label = any(label in head for label in AI_LABELS)
    if ai and not has_label:
        problems.append("AI video but no AI disclosure at the top "
                        "(AI Custom / AI Concept)")
    if not ai and any(label in text for label in AI_LABELS):
        problems.append("AI label present but the video is not AI")
    if sandbox and "linux sandbox" not in text.lower():
        problems.append("Linux sandbox naming missing")
    return problems


def main(argv):
    flags = {arg for arg in argv if arg.startswith("--")}
    words = [arg for arg in argv if not arg.startswith("--")]
    if len(words) != 2 or words[0] != "check":
        print("NOT-RUN: usage — desccheck.py check [--ai] [--sandbox] "
              "[--affiliate] <file|->")
        return 2
    try:
        text = read_text(words[1])
    except OSError as problem:
        print(f"NOT-RUN: cannot read {words[1]}: {problem}")
        return 2
    problems = check_description(text, ai="--ai" in flags,
                                 sandbox="--sandbox" in flags,
                                 affiliate="--affiliate" in flags)
    if problems:
        print("FAIL — description")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print("PASS — description")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
