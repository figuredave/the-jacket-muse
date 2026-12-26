#!/usr/bin/env python3
"""SCRIPTCHECK — no repeated phrasings in scripts (David's rule:
patterns.md NO REPEATED PHRASINGS IN SCRIPTS, 2026-12-25 — the
same phrasing, sentence shape, stock transition or construction
must not recur in any script or narration; varied wording is
law, not style). The script-level form of the redundancy law,
checked mechanically:

  - a word SHINGLE (7 consecutive words) that appears in two
    different sentences of the script set is a repeated phrasing
  - a whole sentence repeated verbatim is flagged on its own
  - short functional lines (stage directions under 5 words,
    blank lines, headings) are ignored — the law governs
    phrasing, not labels

  scriptcheck.py check <script-file> [more files...]

All files given are checked as ONE set: a phrasing repeated
across two scripts is the same defect as inside one.
Exit: 0 = clean, 1 = repeats found (each printed with both
locations), 2 = NOT-RUN / usage.
"""
import re, sys

SHINGLE = 7
MIN_SENTENCE_WORDS = 5


def sentences_of(path):
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    found = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        for sentence in re.split(r"(?<=[.!?])\s+", stripped):
            words = re.findall(r"[a-z0-9']+", sentence.lower())
            if len(words) >= MIN_SENTENCE_WORDS:
                found.append((path, line_number, sentence.strip(),
                              words))
    return found


def shingles_of(words):
    return {" ".join(words[start:start + SHINGLE])
            for start in range(len(words) - SHINGLE + 1)}


def absorb_sentence(record, seen_sentences, seen_shingles):
    """Fold one sentence into the seen-maps; return its problems."""
    name, line_number, sentence, words = record
    where = f"{name}:{line_number}"
    problems = []
    key = " ".join(words)
    if key in seen_sentences:
        problems.append(
            f"REPEATED SENTENCE at {where} (first at "
            f"{seen_sentences[key]}): {sentence[:80]}")
    else:
        seen_sentences[key] = where
    for shingle in shingles_of(words):
        if shingle in seen_shingles and seen_shingles[shingle] != where:
            problems.append(
                f"REPEATED PHRASING at {where} (first at "
                f"{seen_shingles[shingle]}): '{shingle}...'")
            break
        seen_shingles.setdefault(shingle, where)
    return problems


def check(paths):
    problems = []
    seen_shingles = {}
    seen_sentences = {}
    for path in paths:
        for record in sentences_of(path):
            problems.extend(absorb_sentence(
                record, seen_sentences, seen_shingles))
    return problems


def main(argv):
    if len(argv) < 2 or argv[0] != "check":
        print("NOT-RUN: usage — scriptcheck.py check <file> [more...]")
        return 2
    try:
        problems = check(argv[1:])
    except OSError as problem:
        print(f"NOT-RUN: cannot read a script file: {problem}")
        return 2
    if problems:
        print(f"SCRIPTCHECK — {len(problems)} repeat(s):")
        for problem in problems:
            print(f"  {problem}")
        return 1
    print("SCRIPTCHECK — clean: no repeated phrasing in the set")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
