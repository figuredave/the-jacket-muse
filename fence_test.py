#!/usr/bin/env python3
"""Tests for fence.py — the refusal cases are the point: a fenced-out
(old) token refused forever, a skipped generation refused, rollback to
an unrecorded chapter refused, rollback beyond the one-step bound
refused, rollback to the latest recorded chapter allowed."""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.join(HERE, "fence.py")
RESULTS = []


def case(name, ok, detail=""):
    RESULTS.append((name, ok))
    print(("PASS " if ok else "FAIL ") + name +
          ((" — " + detail) if detail and not ok else ""))


def run(env, *args):
    return subprocess.run([sys.executable, TARGET] + list(args),
                          capture_output=True, text=True, env=env)


def chapter_line(name):
    entry = {"chapter": name, "frozen": {"gate.json": "a" * 64}}
    return json.dumps({"entry": json.dumps(entry)}) + "\n"


def main():
    scratch = tempfile.mkdtemp(prefix="fence-test-")
    env = dict(os.environ)
    env["FENCE_FILE"] = os.path.join(scratch, "fence.json")
    book = os.path.join(scratch, "chapters.jsonl")
    env["FENCE_CHAPTERS"] = book
    with open(book, "w", encoding="utf-8") as handle:
        handle.write(chapter_line("Old Chapter"))
        handle.write(chapter_line("Middle Chapter"))
        handle.write(chapter_line("Latest Chapter"))
    proc = run(env, "init")
    token_one = proc.stdout.split("token ")[-1].strip()
    case("init raises generation 1", proc.returncode == 0 and
         token_one.startswith("gen1-"), proc.stdout)
    proc = run(env, "check", token_one)
    case("current token validates", proc.returncode == 0)
    proc = run(env, "succeed", "3")
    case("skipped generation refused", proc.returncode == 1)
    proc = run(env, "succeed", "2")
    token_two = ""
    for word in proc.stdout.split():
        if word.startswith("gen2-"):
            token_two = word.rstrip(";")
    case("succession rotates the token",
         proc.returncode == 0 and token_two.startswith("gen2-"),
         proc.stdout)
    proc = run(env, "check", token_one)
    case("fenced-out token refused forever",
         proc.returncode == 1 and "FENCED-OUT" in proc.stdout)
    proc = run(env, "check", token_two)
    case("new token validates", proc.returncode == 0)
    proc = run(env, "rollback", "--to", "Never Recorded")
    case("rollback to unrecorded chapter refused",
         proc.returncode == 1 and "not a recorded" in proc.stdout)
    proc = run(env, "rollback", "--to", "Old Chapter")
    case("rollback beyond the one-step bound refused",
         proc.returncode == 1 and "bound" in proc.stdout, proc.stdout)
    proc = run(env, "rollback", "--to", "Latest Chapter")
    case("rollback one step to recorded chapter allowed",
         proc.returncode == 0 and "ROLLBACK RECORDED" in proc.stdout,
         proc.stdout)
    failed = [name for name, ok in RESULTS if not ok]
    print(f"fence_test: {len(RESULTS) - len(failed)}/"
          f"{len(RESULTS)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
