#!/usr/bin/env python3
"""THE ADD GATE — NO REAL JOB = DON'T ADD, at the door (David,
2026-12-25; patterns.md:89: a thing is added only when it is needable
— a real job exists for it — and necessary). app_retirement.py audits
citizens AFTER the fact; nothing checked a proposed citizen at the
door. The Words Hunt spot-check (words-hunt.md, 2026-12-26) found the
gate missing. This is the gate.

THE CHECK: the job statement must name real recurring work, and real
work leaves a FOOTPRINT. The gate searches the standing records —
sandbox state.json, beat.json (the recurring obligations), gate.json
(its venues), and the queue files (rebuild-queue.json) — for the job
statement's own significant words. A footprint found = the work
already exists in the system's life = PASS, with the hits cited.
No footprint = NO-REAL-JOB, refused at the door.

THE ONE OVERRIDE IS DAVID HIMSELF: a direct order citation
(--order "<citation>") passes the gate, because his direct order IS
a real job. The citation is recorded with the verdict either way.

Run: addgate.py check "<proposed citizen>" --job "<the real job>"
         [--order "<David-order citation>"]
ADDGATE_SOURCES (os.pathsep list of files) overrides the searched
records, for tests and fixtures.
Exit: 0 = PASS, 1 = NO-REAL-JOB refused, 2 = usage / NOT-RUN.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
STOPWORDS = {"the", "a", "an", "and", "or", "of", "to", "in", "on",
             "for", "with", "every", "each", "all", "that", "this",
             "it", "its", "is", "are", "be", "by", "from", "into",
             "over", "per", "when", "than", "then", "work", "works",
             "job", "real", "standing", "recurring"}


def source_paths():
    raw = os.environ.get("ADDGATE_SOURCES")
    if raw:
        return raw.split(os.pathsep)
    names = ("state.json", "beat.json", "gate.json",
             "rebuild-queue.json")
    return [os.path.join(HERE, name) for name in names]


def significant_words(statement):
    words = re.findall(r"[a-z0-9][a-z0-9\-]*", statement.lower())
    return sorted({word for word in words
                   if len(word) >= 4 and word not in STOPWORDS})


def read_text(path):
    try:
        with open(path, encoding="utf-8", errors="ignore") as handle:
            return handle.read().lower()
    except OSError:
        return None


def find_footprint(statement, paths):
    """{word: [file, ...]} for every significant word found in the
    standing records; None when no source could be read at all."""
    words = significant_words(statement)
    hits = {}
    readable = 0
    for path in paths:
        text = read_text(path)
        if text is None:
            continue
        readable += 1
        label = os.path.basename(path)
        for word in words:
            if word in text:
                hits.setdefault(word, []).append(label)
    if readable == 0:
        return None
    return hits


def judge(statement, order, paths):
    """(verdict, lines): PASS on a David order or a footprint."""
    if order:
        return "PASS", [f"David-order citation on record: {order}",
                        "his direct order IS a real job — the gate "
                        "passes it at the door"]
    hits = find_footprint(statement, paths)
    if hits is None:
        return "NOT-RUN", ["no standing record could be read — the "
                           "gate cannot judge without its records"]
    if hits:
        lines = ["footprint of this work in the standing records:"]
        for word in sorted(hits):
            lines.append(f"  '{word}' in {', '.join(hits[word])}")
        return "PASS", lines
    return "NO-REAL-JOB", ["no footprint: none of the job's words "
                           "appear in state.json, beat.json, "
                           "gate.json venues, or the queue files, "
                           "and no David-order citation was given"]


def main(arguments):
    if len(arguments) < 4 or arguments[0] != "check" \
            or "--job" not in arguments:
        print(__doc__)
        return 2
    citizen = arguments[1]
    job_at = arguments.index("--job")
    if job_at + 1 >= len(arguments):
        print(__doc__)
        return 2
    statement = arguments[job_at + 1]
    order = None
    if "--order" in arguments:
        order_at = arguments.index("--order")
        if order_at + 1 < len(arguments):
            order = arguments[order_at + 1]
    verdict, lines = judge(statement, order, source_paths())
    print(f"proposed citizen: {citizen}")
    print(f"job claimed: {statement}")
    for line in lines:
        print("  " + line)
    print(f"VERDICT: {verdict}")
    if verdict == "PASS":
        return 0
    if verdict == "NO-REAL-JOB":
        return 1
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
