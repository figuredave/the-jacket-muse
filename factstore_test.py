#!/usr/bin/env python3
"""FACTSTORE TESTS — fixtures for the memory write gate: each op, the
no-provenance refusal, SUPERSEDE closing a window without touching the
original line (byte-checked), NOOP as a record, and current-vs-history
reads across a supersession. Runs factstore.py as a subprocess against
a throwaway store in a temp directory; the real facts.jsonl is never
touched.
Run: python3 factstore_test.py  (prints PASS lines, exits 0 on success)
"""
import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "factstore.py")
FAILURES = []


def run(store, *arguments):
    env = dict(os.environ, FACTSTORE_FILE=store)
    return subprocess.run([sys.executable, TOOL, *arguments],
                          capture_output=True, text=True, env=env)


def check(label, condition, detail=""):
    print(("PASS " if condition else "FAIL ") + label +
          (f" — {detail}" if detail and not condition else ""))
    if not condition:
        FAILURES.append(label)


def write(store, statement, operation, source="fixture citation",
          extra=()):
    return run(store, "write", statement, "--op", operation,
               "--source", source, *extra)


def read_lines(store):
    with open(store, "rb") as handle:
        return handle.read().splitlines(keepends=True)


def main():
    with tempfile.TemporaryDirectory() as folder:
        store = os.path.join(folder, "facts.jsonl")

        refused = run(store, "write", "sourceless claim", "--op", "ADD")
        check("no provenance is refused",
              refused.returncode == 2 and "REFUSED" in refused.stdout
              and not os.path.exists(store))

        deleted = run(store, "delete", "F0001")
        check("delete verb refuses and names SUPERSEDE",
              deleted.returncode == 2 and "SUPERSEDE" in deleted.stdout
              and not os.path.exists(store))

        added = write(store, "the channel posts on Tuesdays", "ADD",
                      extra=("--valid-from", "2026-01-01"))
        check("ADD writes F0001", added.returncode == 0
              and "ADDED F0001" in added.stdout, added.stdout)

        bad_supersede = write(store, "orphan replacement", "SUPERSEDE",
                              extra=("--supersedes", "F9999"))
        check("SUPERSEDE of a non-live fact is refused",
              bad_supersede.returncode == 2
              and len(read_lines(store)) == 1)

        before = read_lines(store)
        replaced = write(store, "the channel posts on Thursdays",
                         "SUPERSEDE",
                         extra=("--supersedes", "F0001",
                                "--valid-from", "2026-06-01"))
        after = read_lines(store)
        check("SUPERSEDE adds fact + closure records",
              replaced.returncode == 0 and len(after) == len(before) + 2,
              replaced.stdout)
        check("original line byte-identical after SUPERSEDE",
              after[:len(before)] == before)

        old_view = run(store, "get", "F0001")
        check("get shows closed window + superseded-by",
              "2026-01-01 .. 2026-06-01" in old_view.stdout
              and "superseded by: F0002" in old_view.stdout,
              old_view.stdout)
        new_view = run(store, "get", "F0002")
        check("get shows provenance on the new fact",
              "fixture citation" in new_view.stdout
              and "supersedes: F0001" in new_view.stdout)

        current_old = run(store, "current", "Tuesdays")
        current_new = run(store, "current", "Thursdays")
        check("current excludes the superseded fact",
              "NO CURRENT FACTS" in current_old.stdout)
        check("current includes the live replacement",
              "F0002" in current_new.stdout)

        history = run(store, "history", "F0001")
        check("history walks the supersession chain",
              "F0001" in history.stdout and "F0002" in history.stdout
              and history.stdout.index("F0001")
              < history.stdout.index("F0002"), history.stdout)

        updated = write(store, "the channel posts on Thursdays (EST)",
                        "UPDATE", extra=("--supersedes", "F0002"))
        view = run(store, "get", "F0002")
        check("UPDATE revises in place, same id, revisions counted",
              updated.returncode == 0 and "Thursdays (EST)" in view.stdout
              and "revisions: 2" in view.stdout, view.stdout)

        noop = write(store, "checked: posting day unchanged, no write "
                            "needed", "NOOP", extra=("--supersedes",
                                                       "F0002"))
        records = [json.loads(line) for line in read_lines(store)]
        noop_records = [rec for rec in records if rec["kind"] == "noop"]
        check("NOOP appends a record stating why nothing changed",
              noop.returncode == 0 and len(noop_records) == 1
              and "no write needed" in noop_records[0]["statement"])

        update_dead = write(store, "reviving a closed fact", "UPDATE",
                            extra=("--supersedes", "F0001"))
        check("UPDATE of a superseded fact is refused",
              update_dead.returncode == 2)

        verified = run(store, "verify")
        check("hash chain verifies clean",
              verified.returncode == 0
              and "CHAIN CLEAN" in verified.stdout, verified.stdout)

    print("ALL PASS" if not FAILURES else f"{len(FAILURES)} FAILURES")
    return 0 if not FAILURES else 1


if __name__ == "__main__":
    sys.exit(main())
