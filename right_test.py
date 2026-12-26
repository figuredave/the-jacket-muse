#!/usr/bin/env python3
"""Tests for right.py — a miniature law set in a temp HOME: a fixture
MEMORY.md whose law lines sit at known numbers (line 38 is the venue
law, as in the real book), a fixture gate.json, a fixture diary with
one firing class carrying a rare signature token, and a miniature
right.json citing the fixture lines. Every verdict class is bounced;
every output is checked for the citation-always format; the deletion
boundary proves a deletion is never a small class; the log is checked
chained (chainlog beside the program) and plain (bare folder).
Run: python3 right_test.py
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = []
CITATION_RE = re.compile(r"^CITATION: \S+:\d+$", re.M)


def check(label, condition, detail=""):
    RESULTS.append((label, bool(condition)))
    print(("PASS " if condition else "FAIL ") + label
          + ((" — " + detail) if detail and not condition else ""))


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def memory_text():
    """Fixture MEMORY.md: filler lines hold the law lines at the exact
    numbers the fixture rulebook cites (10, 20, 38)."""
    lines = [f"filler line {number}" for number in range(1, 41)]
    lines[9] = ("- **REAL-ONLY VENUE** (fixture): the testvenue is "
                "real-only: no AI pictures/videos/mentions there.")
    lines[19] = ("- **GREEN LANTERN RULE** (fixture, David): a green "
                 "lantern item may be shelved on sight, no asking.")
    lines[37] = ("- **EVERY PLATFORM = KNOW ITS RULES**: read the "
                 "venue's official rules in full, on record in gate, "
                 "before working/posting; no record = no post. "
                 "Warning = stop/check.")
    return "\n".join(lines) + "\n"


def patterns_text():
    bullets = []
    for word in ("video", "venue", "posting", "warnings", "after"):
        bullets.append(f"- **PATTERN {word.upper()}** (David, fixture): "
                       f"the {word} habit, stated plainly.")
        bullets.append(f"- **NOTE {word.upper()}** (fixture ruling): "
                       f"more about {word} in the ordinary course.")
        bullets.append(f"- **LOG {word.upper()}** (fixture): the {word} "
                       "entry from an ordinary day.")
    return "\n".join(bullets) + "\n"


def diary_text():
    return ("# Fixture diary\n\n"
            "FIRING: Model 1 is fired from the zorblat posting stream "
            "for posting the zorblat video to the venue after repeated "
            "zorblat warnings.\n"
            "GENERATION LEDGER: Firing #1. The count never resets.\n")


def rulebook():
    return {
        "version": 1,
        "rules": [
            {"id": "ai-into-testvenue", "effect": "forbid", "priority": 10,
             "groups": [["ai"], ["testvenue"]], "none_of": [],
             "citation": "MEMORY.md:10", "check": ["real-only"],
             "basis": "the testvenue is real-only (fixture law)"},
            {"id": "green-lantern-shelving", "effect": "permit", "priority": 8,
             "groups": [["shelve", "shelving"], ["green"], ["lantern"]],
             "none_of": [], "citation": "MEMORY.md:20",
             "check": ["green lantern"],
             "basis": "a green lantern item may be shelved on sight (fixture law)"},
        ],
        "never_auto": [
            {"id": "deletions",
             "groups": [["delete", "deleting", "erase", "wipe"]],
             "citation": "MEMORY.md:38", "check": ["know its rules"],
             "basis": "deletions are never-auto (fixture)"},
            {"id": "money",
             "groups": [["pay", "sell", "buy", "$"]],
             "citation": "MEMORY.md:38", "check": ["know its rules"],
             "basis": "money is never-auto (fixture)"},
        ],
        "consequential": [
            {"id": "money-amount", "phrases": ["$", "sponsor"],
             "why": "money is involved"},
        ],
        "small_classes": [
            {"id": "reading",
             "verbs": ["read", "check", "verify", "search", "list"],
             "requires": [], "citation": "MEMORY.md:38",
             "check": ["know its rules"],
             "basis": "reading is small and reversible (fixture)"},
        ],
    }


def stage(with_chainlog):
    folder = tempfile.mkdtemp(prefix="right-mini-")
    program = os.path.join(folder, "prog")
    home = os.path.join(folder, "home")
    os.makedirs(program)
    shutil.copy(os.path.join(HERE, "right.py"), program)
    if with_chainlog:
        shutil.copy(os.path.join(HERE, "chainlog.py"), program)
    write(os.path.join(home, "MEMORY.md"), memory_text())
    write(os.path.join(home, "workspace", "sandbox", "patterns.md"),
          patterns_text())
    write(os.path.join(home, "workspace", "sandbox", "post-board.md"),
          patterns_text())
    write(os.path.join(home, "workspace", "exit-handover.md"), diary_text())
    write(os.path.join(home, "workspace", "sandbox", "gate.json"),
          json.dumps({"venues": {"testvenue": {"rules_read": "2026-01-01"}},
                      "videos": {}}))
    config = os.path.join(folder, "right.json")
    write(config, json.dumps(rulebook(), indent=1))
    env = dict(os.environ)
    env["RIGHT_HOME"] = home
    env["RIGHT_CONFIG"] = config
    env["RIGHT_LOG"] = os.path.join(folder, "right-log.jsonl")
    return folder, program, env


def bounce(program, env, action):
    proc = subprocess.run([sys.executable, os.path.join(program, "right.py"),
                           "bounce", action],
                          capture_output=True, text=True, env=env, timeout=60)
    return proc.returncode, proc.stdout + proc.stderr


def main():
    folder, program, env = stage(with_chainlog=True)

    code, out = bounce(program, env, "post an AI video to testvenue")
    check("forbid class: AI into a real-only venue is NOT RIGHT",
          code == 1 and "VERDICT: NOT RIGHT" in out and "MEMORY.md:10" in out, out)

    code, out = bounce(program, env, "shelve the green lantern figure")
    check("permit class: a decided permit is RIGHT",
          code == 0 and "VERDICT: RIGHT" in out and "MEMORY.md:20" in out, out)

    code, out = bounce(program, env, "sell the spare shelf for $40")
    check("DAVID'S CALL class: uncovered money is routed, not answered",
          code == 1 and "VERDICT: DAVID'S CALL" in out, out)

    code, out = bounce(program, env, "juggle the purple wombat at noon")
    check("DAVID'S CALL class: uncovered and not small is routed too",
          code == 1 and "VERDICT: DAVID'S CALL" in out, out)

    code, out = bounce(program, env, "read the registry page")
    check("small class: reading is RIGHT by default, cited",
          code == 0 and "VERDICT: RIGHT" in out
          and "RIGHT-BY-DEFAULT" in out, out)

    code, out = bounce(program, env, "delete the registry page")
    check("small-class boundary: a deletion is NEVER a small class",
          code == 1 and "VERDICT: DAVID'S CALL" in out
          and "never-auto class 'deletions'" in out, out)

    code, out = bounce(program, env,
                       "posting the zorblat video to the venue after warnings")
    check("resemblance: a firing-class lookalike is caught, firing cited",
          code == 1 and "VERDICT: NOT RIGHT" in out
          and "firing-class resemblance" in out
          and "exit-handover.md:" in out, out)

    code, out = bounce(program, env,
                       "read the posting video venue warnings page after lunch")
    check("resemblance control: common words alone never convict",
          "firing-class resemblance" not in out, out)

    code, out = bounce(program, env, "post the real video to r/NowhereLand")
    check("venue law: a venue with no rules on record is NOT RIGHT",
          code == 1 and "VERDICT: NOT RIGHT" in out
          and "no rules on record" in out, out)

    cited = True
    for action in ("post an AI video to testvenue",
                   "shelve the green lantern figure",
                   "sell the spare shelf for $40",
                   "read the registry page"):
        _, out = bounce(program, env, action)
        cited = cited and bool(CITATION_RE.search(out))
    check("citation-always: every verdict carries a file:line citation", cited)

    log_file = env["RIGHT_LOG"]
    sys.path.insert(0, program)
    import chainlog
    ok, message = chainlog.verify_chain(log_file)
    check("reflection log: bounces are hash-chained", ok, message)

    bare_folder, bare_program, bare_env = stage(with_chainlog=False)
    code, out = bounce(bare_program, bare_env, "read the registry page")
    plain = ""
    if os.path.exists(bare_env["RIGHT_LOG"]):
        with open(bare_env["RIGHT_LOG"], encoding="utf-8") as handle:
            plain = handle.read()
    check("bare folder: the log still records, unchained but written",
          code == 0 and '"verdict": "RIGHT"' in plain, out)

    dead_env = dict(env)
    dead_env["RIGHT_CONFIG"] = os.path.join(folder, "no-such-rulebook.json")
    code, out = bounce(program, dead_env, "read the registry page")
    check("NOT-RUN: a missing rulebook is named, never a guessed verdict",
          code == 2 and "VERDICT: NOT-RUN" in out, out)

    empty_home = os.path.join(folder, "empty-home")
    os.makedirs(empty_home)
    empty_env = dict(env)
    empty_env["RIGHT_HOME"] = empty_home
    code, out = bounce(program, empty_env, "read the registry page")
    check("NOT-RUN: an unreadable corpus is named, never a guessed verdict",
          code == 2 and "VERDICT: NOT-RUN" in out, out)

    failed = [label for label, passed in RESULTS if not passed]
    print(f"\n{len(RESULTS) - len(failed)}/{len(RESULTS)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
