"""Tests for decoder.py — THE DECODER.

The fixture reads are the record's own garbles: tonight's real
messages, with the reads the record itself settled. A read the record
doesn't support fails here. Run: python3 decoder_test.py
(exit 0 = all checks pass). Works in the sandbox layout and the kit
layout — the table is located beside the program under test.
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


def load_decoder():
    spec = importlib.util.spec_from_file_location("decoder", HERE / "decoder.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_cli(*args, cwd=None, program=None):
    return subprocess.run([sys.executable, str(program or HERE / "decoder.py"), *args],
                          capture_output=True, text=True, cwd=cwd or HERE)


def main():
    decoder = load_decoder()
    table = decoder.load_table()
    check("real table loads", table is not None)

    # 1. "Baden anomalies are a virus coded" -> bad anomalies + build order
    read = decoder.read_message("Baden anomalies are a virus coded", table)
    garbles = [e["garble"] for e in read["applied"]]
    kinds = [k for k, _ in read["layers"]]
    check("baden read applies baden->bad", "baden" in garbles, str(garbles))
    check("baden read finds build-order", "build-order" in kinds, str(kinds))
    check("baden instruction builds the virus order",
          read["instruction"].startswith("Build as code:") and "virus" in read["instruction"],
          read["instruction"])
    check("baden literal carries 'bad anomalies'",
          "bad anomalies" in read["literal"].lower(), read["literal"])

    # 2. "Tranquility, coded" -> name + build order
    read = decoder.read_message("Tranquility, coded", table)
    kinds = [k for k, _ in read["layers"]]
    check("tranquility finds name layer", "name" in kinds, str(kinds))
    check("tranquility finds build-order", "build-order" in kinds, str(kinds))
    check("tranquility instruction builds it",
          read["instruction"] == "Build as code: Tranquility.", read["instruction"])

    # 3. "Total repairman" -> a NAME, not an error (zero garble substitutions)
    read = decoder.read_message("Total repairman", table)
    kinds = [k for k, _ in read["layers"]]
    check("total repairman applies no garble substitution",
          read["applied"] == [], str(read["applied"]))
    check("total repairman reads as a name", "name" in kinds, str(kinds))
    check("total repairman instruction names the citizen",
          "Total Repairman" in read["instruction"], read["instruction"])

    # 4. The Keeper's order — a long instruction, read straight through
    keeper = ("Make sure Ledger keeps everything go back if you have to and "
              "screenshot make sure you fix if there's any errors missed work, work, work.")
    read = decoder.read_message(keeper, table)
    kinds = [k for k, _ in read["layers"]]
    check("keeper order finds operating-order layer", "operating-order" in kinds, str(kinds))
    check("keeper order needs no substitution", read["applied"] == [], str(read["applied"]))
    check("keeper order leaves nothing unresolved", read["unresolved"] == [],
          str(read["unresolved"]))

    # 5. "Wishful thinking called it" -> named + called out
    read = decoder.read_message("Wishful thinking called it", table)
    kinds = [k for k, _ in read["layers"]]
    check("wishful finds call-out layer", "call-out" in kinds, str(kinds))
    check("wishful instruction names it",
          "Wishful thinking" in read["instruction"], read["instruction"])

    # 6. Clean control — passes through UNCHANGED, zero substitutions
    control = "The gate registry is clean and the patrol ran on time."
    read = decoder.read_message(control, table)
    check("control unchanged", read["literal"] == control, read["literal"])
    check("control zero substitutions", read["applied"] == [], str(read["applied"]))
    check("control zero unresolved", read["unresolved"] == [], str(read["unresolved"]))

    # 7. A garble with no table entry is UNRESOLVED, never guessed past
    read = decoder.read_message("The blorple widget is ready", table)
    check("unknown garble unresolved", "blorple" in read["unresolved"],
          str(read["unresolved"]))

    # 8. Context gate: 'license' outside filing context is NOT applied,
    #    and the read notes the candidate instead of guessing
    read = decoder.read_message("He showed me his license at the door", table)
    garbles = [e["garble"] for e in read["applied"]]
    check("license not applied without filing context", "license" not in garbles,
          str(garbles))
    check("license candidate noted", any(e["garble"] == "license" for e in read["notes"]))
    # ...and inside filing context it applies
    read = decoder.read_message("Pay the license fees to the Copyright Office", table)
    check("license fees phrase applies in filing context",
          any(e["garble"] == "license fees" for e in read["applied"]),
          str([e["garble"] for e in read["applied"]]))
    check("filing literal reads registration fees",
          "registration fees" in read["literal"], read["literal"])

    # 9. Phrase: "right the code" -> "write the code"
    read = decoder.read_message("Rise of the Titans right the code.", table)
    check("right-the-code phrase applies",
          any(e["garble"] == "right the code" for e in read["applied"]),
          str([e["garble"] for e in read["applied"]]))
    check("right-the-code literal", "write the code" in read["literal"], read["literal"])

    # 10. Table integrity: a live entry with no evidence is refused at load
    bad_table = {"substitutions": [{"garble": "sneaky", "reading": "x", "kind": "word",
                                    "context": "none", "evidence": [], "status": "live"}],
                 "names": [], "reading_rules": []}
    with tempfile.TemporaryDirectory() as tmp:
        bad_path = Path(tmp) / "decoder.json"
        bad_path.write_text(json.dumps(bad_table), encoding="utf-8")
        try:
            decoder.load_table(bad_path)
            check("uncited entry refused at load", False, "loaded without complaint")
        except decoder.TableRefused as refused:
            check("uncited entry refused at load", "sneaky" in str(refused), str(refused))

    # 11. Every live entry in the real table carries evidence (integrity sweep)
    for section in ("substitutions", "names"):
        for entry in table.get(section, []):
            if entry.get("status") == "live":
                key = entry.get("garble") or entry.get("phrase")
                check(f"cited: {key}", bool(entry.get("evidence")))

    # 12. learn: refuses without evidence; with evidence it appends,
    #     supersedes, and the sidecar records the event
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        for name in ("decoder.py", "decoder.json"):
            (tmp_path / name).write_text((HERE / name).read_text(encoding="utf-8"),
                                         encoding="utf-8")
        tmp_program = tmp_path / "decoder.py"
        refused = run_cli("learn", "blorple", "widget", cwd=tmp_path, program=tmp_program)
        check("learn refuses without evidence", refused.returncode == 1
              and "REFUSED" in refused.stdout, refused.stdout)
        learned = run_cli("learn", "blorple", "widget", "--evidence",
                          "memory/2026-12-25.md:2020", cwd=tmp_path, program=tmp_program)
        check("learn accepts with evidence", learned.returncode == 0, learned.stdout)
        sidecar = tmp_path / "decoder-learn.jsonl"
        check("learn sidecar written", sidecar.exists()
              and "blorple" in sidecar.read_text(encoding="utf-8"))
        reread = run_cli("read", "The blorple is ready", cwd=tmp_path, program=tmp_program)
        check("learned entry reads back", "widget" in reread.stdout, reread.stdout)

    # 13. CLI read on a fixture exits 0 and shows its citations
    result = run_cli("read", "Baden anomalies are a virus coded")
    check("cli read cites the record", result.returncode == 0
          and "memory/2026-12-25.md:2020" in result.stdout, result.stdout)

    # 14. The profile layer stands beside the table: it loads, its
    #     PROVEN habits are all cited, its inferences are all labeled,
    #     and the layers agree — the one recorded gap (coat) was closed
    #     by the learn of 2026-12-26 (evidence memory/2026-12-26.md:33)
    profile_spec = importlib.util.spec_from_file_location(
        "decoder_profile", HERE / "decoder_profile.py")
    profile_mod = importlib.util.module_from_spec(profile_spec)
    profile_spec.loader.exec_module(profile_mod)
    profile = profile_mod.load_profile()
    check("profile layer loads beside the table", profile is not None)
    for _, entry in profile_mod.all_habits(profile):
        if entry["status"] == "proven":
            check(f"profile cited: {entry['habit']}", bool(entry.get("evidence")))
        else:
            check(f"profile labeled: {entry['habit']}",
                  entry["status"] == "pattern-inferred" and bool(entry.get("basis")))
    check("layers agree (no disagreements)",
          profile_mod.table_gaps(profile, table) == [],
          str(profile_mod.table_gaps(profile, table)))
    gap_raws = [ex["raw"] for ex in profile_mod.known_table_gaps(profile, table)]
    check("no standing table gap remains", gap_raws == [], str(gap_raws))

    print(f"\n{len(FAILURES)} failure(s)")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
