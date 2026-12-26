"""Tests for decoder_profile.py — THE DECODER'S PROFILE LAYER.

The fixtures are the record's own messages, with the habits the
record itself settled. A habit the record doesn't support fails
here. Run: python3 decoder_profile_test.py (exit 0 = all checks
pass). Works in the sandbox layout and the kit layout — the profile
is located beside the program under test.
"""

import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FAILURES = []


def check(label, condition, detail=""):
    if condition:
        print(f"PASS {label}")
    else:
        print(f"FAIL {label} {detail}")
        FAILURES.append(label)


def load_module(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_cli(*args, cwd=None):
    return subprocess.run([sys.executable, str(HERE / "decoder_profile.py"), *args],
                          capture_output=True, text=True, cwd=cwd or HERE)


def habit_ids(hints):
    return [habit for habit, _ in hints]


def main():
    profile_mod = load_module("decoder_profile")
    decoder = load_module("decoder")
    profile = profile_mod.load_profile()
    table = decoder.load_table()
    check("real profile loads", profile is not None)
    check("real table loads beside it", table is not None)

    habits = profile_mod.all_habits(profile)
    proven = [e for _, e in habits if e["status"] == "proven"]
    inferred = [e for _, e in habits if e["status"] == "pattern-inferred"]
    check("profile carries proven habits", len(proven) >= 8, str(len(proven)))
    check("profile carries labeled inferences", len(inferred) >= 1, str(len(inferred)))

    # 1. Every PROVEN habit carries a recorded instance (integrity sweep)
    for entry in proven:
        check(f"cited: {entry['habit']}", bool(entry.get("evidence")))

    # 2. Every PATTERN-INFERRED habit is labeled and states its basis —
    #    and never presents itself as proven
    for entry in inferred:
        check(f"labeled inference: {entry['habit']}",
              entry["status"] == "pattern-inferred" and bool(entry.get("basis"))
              and "PATTERN-INFERRED" in entry["basis"])

    # 3. A PROVEN entry with no evidence is refused at load, named
    bad = {"phonetic_habits": [{"habit": "sneaky-habit", "status": "proven",
                                "description": "x", "examples": []}],
           "structural_habits": []}
    with tempfile.TemporaryDirectory() as tmp:
        bad_path = Path(tmp) / "decoder-profile.json"
        bad_path.write_text(json.dumps(bad), encoding="utf-8")
        try:
            profile_mod.load_profile(bad_path)
            check("uncited proven habit refused", False, "loaded without complaint")
        except profile_mod.ProfileRefused as refused:
            check("uncited proven habit refused", "sneaky-habit" in str(refused),
                  str(refused))

    # 4. A PATTERN-INFERRED entry with no basis is refused at load, named
    bad2 = {"phonetic_habits": [],
            "structural_habits": [{"habit": "bare-guess", "status": "pattern-inferred",
                                   "description": "x", "examples": []}]}
    with tempfile.TemporaryDirectory() as tmp:
        bad_path = Path(tmp) / "decoder-profile.json"
        bad_path.write_text(json.dumps(bad2), encoding="utf-8")
        try:
            profile_mod.load_profile(bad_path)
            check("basis-less inference refused", False, "loaded without complaint")
        except profile_mod.ProfileRefused as refused:
            check("basis-less inference refused", "bare-guess" in str(refused),
                  str(refused))

    # 5. The layers agree where the profile says they do. The one
    #    recorded gap the record named — 'coat' -> the Jacket, standing
    #    in the day file (2026-12-26) ahead of the table — was closed by
    #    the Decoder's own learn (evidence memory/2026-12-26.md:33) and
    #    the profile's mark flipped to match; no standing gap remains,
    #    and the layers must show exactly that.
    disagreements = profile_mod.table_gaps(profile, table)
    check("no layer disagreements", disagreements == [], str(disagreements))
    gaps = profile_mod.known_table_gaps(profile, table)
    gap_raws = [ex["raw"] for ex in gaps]
    check("no standing table gap remains", gap_raws == [], str(gap_raws))

    # 6. Hints on the record's own messages
    hints = profile_mod.message_hints("Tranquility, coded", profile, table)
    ids = habit_ids(hints)
    check("tranquility hints name-first fragment", "name-first-fragment" in ids, str(ids))
    check("tranquility hints suffix compression", "suffix-compression" in ids, str(ids))

    hints = profile_mod.message_hints("Total repairman", profile, table)
    check("total repairman hints a naming shape",
          "name-first-fragment" in habit_ids(hints), str(habit_ids(hints)))

    keeper = ("Make sure Ledger keeps everything go back if you have to and "
              "screenshot make sure you fix if there's any errors missed work, work, work.")
    hints = profile_mod.message_hints(keeper, profile, table)
    check("keeper order hints stacked followups",
          "stacked-followups" in habit_ids(hints), str(habit_ids(hints)))

    hints = profile_mod.message_hints("Baden anomalies are a virus coded", profile, table)
    ids = habit_ids(hints)
    check("baden hints the garble channel", "sound-alike-name-rendering" in ids, str(ids))
    check("baden hints suffix compression", "suffix-compression" in ids, str(ids))

    # 7. Clean control — no habit fires on an ordinary system sentence
    control = "The gate registry is clean and the patrol ran on time."
    hints = profile_mod.message_hints(control, profile, table)
    check("control fires no habit", hints == [], str(hints))

    # 8. CLI: check exits 0 with no gap or note left to name (the coat
    #    catch closed the only one); profile prints marks
    result = run_cli("check")
    check("cli check clean after the coat catch",
          result.returncode == 0 and "TABLE GAP" not in result.stdout
          and "TABLE NOTE" not in result.stdout, result.stdout)
    result = run_cli("profile")
    check("cli profile shows both marks",
          result.returncode == 0 and "PROVEN" in result.stdout
          and "PATTERN-INFERRED" in result.stdout, result.stdout[:200])

    print(f"\n{len(FAILURES)} failure(s)")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
