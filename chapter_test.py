#!/usr/bin/env python3
"""Tests for chapter.py — a miniature city in a temp dir: a close that
names its double-live instead of hiding it, an unlearned loss carried
as debt, an open refused while a chapter stands unclosed, the carried
list arriving verbatim at the next opening, a frozen manifest that
catches a post-close edit, and refusals when a gauntlet source is
missing. One bare-folder run proves the plain-append fallback.
Run: python3 chapter_test.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = []


def check(label, condition, detail=""):
    RESULTS.append((label, bool(condition)))
    print(("PASS " if condition else "FAIL ") + label
          + ((" — " + detail) if detail and not condition else ""))


def write(folder, name, data):
    with open(os.path.join(folder, name), "w", encoding="utf-8") as handle:
        if isinstance(data, str):
            handle.write(data)
        else:
            json.dump(data, handle)


def seed(folder):
    write(folder, "versions.json", [
        {"artifact": "widget", "version": "v1", "venue": "testvenue",
         "status": "live", "evidence": "first build"},
        {"artifact": "widget", "version": "v2", "venue": "testvenue",
         "status": "live", "evidence": "second build"},
        {"artifact": "gadget", "version": "v1", "venue": "testvenue",
         "status": "live", "evidence": "only build"},
    ])
    write(folder, "gate.json", {"venues": {"testvenue": {}}, "videos": {
        "realvid1": {"desc_check": "clean", "studio_ai": "No"},
        "heldvid1": {"desc_check": None, "studio_ai": "blank"},
        "aivid1": {"desc_check": "ai_marked", "studio_ai": "Yes"},
        "provvid1": {"desc_check": None, "studio_ai": "No"},
    }})
    write(folder, "trustledger.json", {"streams": {
        "posting": {"streak": 3, "best": 3, "last_failure": {"ref": "x"}},
        "dog-patrol": {"streak": 5, "best": 5, "last_failure": None},
    }})
    write(folder, "margin.json", {"limits": [
        {"name": "crew_cap", "limit": 4, "direction": "max",
         "rule": "minus_one", "unit": "workers",
         "practice": {"value": 3}},
        {"name": "repost_gap", "limit": 3, "direction": "min",
         "rule": "plus_one", "unit": "days", "practice": {"value": 0}},
    ]})
    write(folder, "redeem-cases.json", {"streams": {"posting": {
        "status": "in redemption", "opened": "2026-01-04",
        "terms": {"required_streak": 10,
                  "make_goods": ["first make-good", "second make-good"]},
    }}})
    losses = [
        {"kind": "loss", "name": "The First Kite", "when": "2026-01-05",
         "left": "The rule: two strings on every kite."},
        {"kind": "loss", "name": "The Second Kite", "when": "2026-01-06",
         "left": "UNLEARNED"},
        {"kind": "loss", "name": "The Later Kite", "when": "2026-02-01",
         "left": "A precedent outside this chapter's span."},
    ]
    write(folder, "neverlost.jsonl",
          "".join(json.dumps(loss) + "\n" for loss in losses))
    pot = [
        {"act": "brew", "candidate": "mini-hybrid", "result": "CANDIDATE"},
        {"act": "taste", "candidate": "mini-hybrid", "result": "PASS"},
        {"act": "brew", "candidate": "mini-untasted", "result": "CANDIDATE"},
    ]
    write(folder, "pot-log.jsonl",
          "".join(json.dumps(row) + "\n" for row in pot))
    write(folder, "forward.py",
          "print('MOVING FORWARD — miniature plan')\n"
          "print()\n"
          "print('BLOCKED (named, never dropped):')\n"
          "print('- [UNBLOCK] Verify the provisional kites at the source')\n"
          "print('   evidence: miniature')\n"
          "print('   blocker: the kite shed is locked')\n"
          "print()\n"
          "print('FOR DAVID (rulings):')\n"
          "print('- none')\n")


def stage(with_chainlog=True, with_forward=True):
    folder = tempfile.mkdtemp(prefix="chapter-mini-")
    shutil.copy(os.path.join(HERE, "chapter.py"), folder)
    if with_chainlog:
        shutil.copy(os.path.join(HERE, "chainlog.py"), folder)
    seed(folder)
    if not with_forward:
        os.remove(os.path.join(folder, "forward.py"))
    return folder


def run_cli(folder, arguments):
    proc = subprocess.run(
        [sys.executable, os.path.join(folder, "chapter.py")] + arguments,
        capture_output=True, text=True, timeout=120)
    return proc.returncode, proc.stdout + proc.stderr


def main():
    folder = stage()
    code, out = run_cli(folder, ["close", "The Kite Chapter",
                                 "--from", "2026-01-01",
                                 "--to", "2026-01-31"])
    check("close runs the gauntlet and writes the record", code == 0, out)
    check("settled names the double-live, never smoothed",
          "DOUBLE-LIVE widget on testvenue: ['v1', 'v2']" in out)
    check("gate balances read at source",
          "4 videos: 1 verified_real, 1 provisional, 1 held, "
          "1 ai_out" in out)
    check("margin breach named at close", "repost_gap: BREACH" in out)
    check("learned carries the in-span loss and its precedent",
          "The First Kite" in out and "two strings" in out)
    check("out-of-span loss is not learned here",
          "The Later Kite" not in out)
    check("unlearned loss becomes a named debt",
          "DEBTS" in out and "The Second Kite" in out
          and "UNLEARNED" in out)
    check("redemption case carried with counted progress",
          "Redemption case OPEN: posting" in out
          and "streak 3/10" in out and "2 make-good(s)" in out)
    check("pot candidates carried, tasted and untasted alike",
          "mini-hybrid" in out and "tasted PASS" in out
          and "mini-untasted" in out and "not yet tasted" in out)
    check("held record carried as David's own check",
          "heldvid1 is the held blank-AI record" in out)
    check("blocked item carried with its blocker",
          "Verify the provisional kites" in out
          and "blocker: the kite shed is locked" in out)

    proc = subprocess.run(
        [sys.executable, os.path.join(folder, "chainlog.py"), "verify",
         os.path.join(folder, "chapters.jsonl")],
        capture_output=True, text=True, timeout=60)
    check("the chapter book's chain verifies",
          proc.returncode == 0 and "CHAIN CLEAN" in proc.stdout,
          proc.stdout + proc.stderr)

    code, out = run_cli(folder, ["close", "The Kite Chapter"])
    check("re-closing a closed chapter is refused",
          code == 1 and "already closed" in out)

    code, out = run_cli(folder, ["verify", "The Kite Chapter"])
    check("frozen manifest re-derives clean before any edit",
          code == 0 and "VERIFY CLEAN" in out, out)

    code, opened = run_cli(folder, ["open", "The String Chapter"])
    check("the next chapter opens from the written close",
          code == 0 and "CHAPTER OPENED" in opened, opened)
    check("carried items arrive verbatim at the opening",
          "Redemption case OPEN: posting" in opened
          and "streak 3/10" in opened
          and "The Second Kite" in opened)

    code, out = run_cli(folder, ["open", "The Third Chapter"])
    check("open refuses while a chapter stands unclosed, naming the "
          "missing gauntlet",
          code == 1 and "The String Chapter" in out
          and "gauntlet" in out and "missing in full" in out)

    code, out = run_cli(folder, ["close", "The String Chapter"])
    check("the open chapter then closes", code == 0, out)

    path = os.path.join(folder, "versions.json")
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text + " ")
    code, out = run_cli(folder, ["verify", "The Kite Chapter"])
    check("a post-close edit is caught by the frozen manifest",
          code == 1 and "versions.json: DRIFTED" in out, out)

    os.remove(os.path.join(folder, "margin.json"))
    code, out = run_cli(folder, ["close", "The Marginless Chapter"])
    check("close refuses incomplete when a gauntlet source is missing",
          code == 1 and "CLOSE REFUSED" in out and "margin.json" in out)

    code, out = run_cli(folder, ["list"])
    check("list shows the chapters in order with their states",
          code == 0 and "The Kite Chapter: CLOSED" in out
          and "The String Chapter: CLOSED" in out, out)
    shutil.rmtree(folder, ignore_errors=True)

    no_forward = stage(with_forward=False)
    code, out = run_cli(no_forward, ["close", "The Forwardless Chapter",
                                     "--from", "2026-01-01",
                                     "--to", "2026-01-31"])
    check("close refuses when blocked items cannot be read",
          code == 1 and "forward.py missing" in out, out)
    shutil.rmtree(no_forward, ignore_errors=True)

    bare = stage(with_chainlog=False)
    code, out = run_cli(bare, ["close", "The Bare Chapter",
                               "--from", "2026-01-01",
                               "--to", "2026-01-31"])
    code_two, out_two = run_cli(bare, ["list"])
    check("bare folder (no chainlog) still closes and lists, plainly",
          code == 0 and code_two == 0 and "The Bare Chapter: CLOSED"
          in out_two, out + out_two)
    shutil.rmtree(bare, ignore_errors=True)

    failed = [label for label, okay in RESULTS if not okay]
    print(f"chapter tests: {len(RESULTS) - len(failed)}/{len(RESULTS)} "
          f"passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
