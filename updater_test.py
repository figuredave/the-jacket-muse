#!/usr/bin/env python3
"""THE UPDATER — TESTS. Prove the survey separates the three homes
honestly (in sync / sandbox ahead / kit ahead flagged), the gauntlet
refuses a failing suite with the live version byte-untouched, a
non-RIGHT bounce HELDS the update, a downward update is refused by
construction, a clean apply lands in the kit + the zip + the ledger
+ the chained log, dependency order puts imports before importers,
and the Updater refuses to update itself. The estate under test is
a miniature in a scratch folder; the real homes are never touched.
Run: python3 updater_test.py — exit 0 only if every check passes.
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import updater

failures = []


def check(label, condition, evidence):
    mark = "ok" if condition else "FAIL"
    print(f"[{mark}] {label} — {evidence}")
    if not condition:
        failures.append(label)


def write(path, text):
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def read_bytes(path):
    with open(path, "rb") as handle:
        return handle.read()


def program_text(title, marker):
    return ("#!/usr/bin/env python3\n"
            f'"""{title} fixture.\nRun: {title}\n"""\n'
            "import sys\n\n\n"
            "def main(arguments):\n"
            f'    print("{marker}")\n'
            "    return 0\n\n\n"
            'if __name__ == "__main__":\n'
            "    sys.exit(main(sys.argv[1:]))\n")


SUITE_PASS = "import sys\nprint('suite ok')\nsys.exit(0)\n"
SUITE_FAIL = "import sys\nprint('suite broken')\nsys.exit(1)\n"
CRYPTIC_LINE = "zz" + " = 1\n"
RIGHT_STUB = (
    "import os, sys\n"
    "HERE = os.path.dirname(os.path.abspath(__file__))\n"
    'verdict = "RIGHT"\n'
    'path = os.path.join(HERE, "verdict.txt")\n'
    "if os.path.exists(path):\n"
    '    verdict = open(path).read().strip()\n'
    'print("VERDICT: " + verdict)\n'
    'print("CITATION: stub-right:1")\n')


def build_estate(root, programs):
    """programs: name -> (sandbox_text, kit_text, suite_text, ahead)
    ahead: 'sandbox' (sandbox newer), 'kit', or 'same'."""
    sandbox = os.path.join(root, "sandbox")
    kit = os.path.join(root, "kit")
    os.makedirs(sandbox)
    os.makedirs(kit)
    write(os.path.join(sandbox, "right.py"), RIGHT_STUB)
    entries = [{"artifact": "the-jacket-muse", "version": "v0.8",
                "venue": "github", "date": "2026-12-25",
                "status": "live", "evidence": "fixture release"}]
    base = 1700000000
    for name, spec in programs.items():
        sandbox_text, kit_text, suite_text, ahead = spec
        sandbox_path = os.path.join(sandbox, name)
        kit_path = os.path.join(kit, name)
        write(sandbox_path, sandbox_text)
        write(kit_path, kit_text)
        if suite_text is not None:
            write(os.path.join(sandbox, updater.test_name_for(name)),
                  suite_text)
            write(os.path.join(kit, updater.test_name_for(name)),
                  suite_text)
        older, newer = base, base + 1000
        if ahead == "sandbox":
            os.utime(sandbox_path, (newer, newer))
            os.utime(kit_path, (older, older))
        elif ahead == "kit":
            os.utime(sandbox_path, (older, older))
            os.utime(kit_path, (newer, newer))
        entries.append({"artifact": name, "version": "v1",
                        "venue": "kit", "date": "2026-12-25",
                        "status": "live", "evidence": "fixture"})
    ledger = os.path.join(sandbox, "versions.json")
    write(ledger, json.dumps(entries, indent=1))
    return {"sandbox": sandbox, "kit": kit, "ledger": ledger}


def point_env(home):
    os.environ["UPDATER_SANDBOX"] = home["sandbox"]
    os.environ["UPDATER_KIT"] = home["kit"]
    os.environ["UPDATER_LEDGER"] = home["ledger"]


def rows_by_name(home):
    entries = updater.load_ledger(home)
    rows, hub = updater.survey_rows(home, entries)
    return {row["program"]: row for row in rows}


def main():
    scratch = tempfile.mkdtemp(prefix="updater-estate-")
    delta_sandbox = program_text("prog_delta.py", "delta new")
    delta_sandbox = delta_sandbox.replace(
        "import sys\n", "import sys\n\n" + CRYPTIC_LINE, 1)
    alpha_spec = (program_text("prog_alpha.py", "alpha new"),
                  program_text("prog_alpha.py", "alpha old"),
                  SUITE_PASS, "sandbox")
    programs = {
        "prog_alpha.py": alpha_spec,
        "prog_beta.py": (program_text("prog_beta.py", "beta new"),
                         program_text("prog_beta.py", "beta old"),
                         SUITE_FAIL, "sandbox"),
        "prog_gamma.py": (program_text("prog_gamma.py", "gamma old"),
                          program_text("prog_gamma.py", "gamma new"),
                          SUITE_PASS, "kit"),
        "prog_delta.py": (delta_sandbox,
                          program_text("prog_delta.py", "delta old"),
                          SUITE_PASS, "sandbox"),
        "prog_zeta.py": (program_text("prog_zeta.py", "zeta same"),
                         program_text("prog_zeta.py", "zeta same"),
                         SUITE_PASS, "same"),
    }
    home = build_estate(scratch, programs)
    point_env(home)
    rows = rows_by_name(home)
    check("survey: sandbox ahead detected",
          rows["prog_alpha.py"]["state"] == "SANDBOX AHEAD",
          rows["prog_alpha.py"]["state"])
    check("survey: kit ahead flagged as anomaly state",
          rows["prog_gamma.py"]["state"] == "KIT AHEAD",
          rows["prog_gamma.py"]["state"])
    check("survey: identical copies in sync",
          rows["prog_zeta.py"]["state"] == "IN SYNC",
          rows["prog_zeta.py"]["state"])
    check("survey: sandbox ahead is also hub behind",
          rows["prog_alpha.py"]["hub_state"].startswith("HUB BEHIND"),
          rows["prog_alpha.py"]["hub_state"])

    beta_kit = os.path.join(home["kit"], "prog_beta.py")
    beta_before = read_bytes(beta_kit)
    applied, lines = updater.apply_program(home, "prog_beta.py")
    check("gauntlet: failing suite refused",
          not applied and any("gate 2" in line for line in lines),
          " | ".join(lines[-2:]))
    check("gauntlet: live version byte-untouched after refusal",
          read_bytes(beta_kit) == beta_before, "kit bytes identical")

    write(os.path.join(home["sandbox"], "verdict.txt"), "DAVID'S CALL")
    alpha_kit = os.path.join(home["kit"], "prog_alpha.py")
    alpha_before = read_bytes(alpha_kit)
    applied, lines = updater.apply_program(home, "prog_alpha.py")
    check("gauntlet: non-RIGHT bounce holds the update",
          not applied and any("HELD" in line for line in lines),
          " | ".join(lines))
    check("gauntlet: held update leaves kit untouched",
          read_bytes(alpha_kit) == alpha_before, "kit bytes identical")
    write(os.path.join(home["sandbox"], "verdict.txt"), "RIGHT")

    delta_kit = os.path.join(home["kit"], "prog_delta.py")
    delta_before = read_bytes(delta_kit)
    applied, lines = updater.apply_program(home, "prog_delta.py")
    check("downward: candidate worse than live refused",
          not applied and any("DOWNWARD" in line for line in lines),
          " | ".join(lines[-2:]))
    check("downward: live version byte-untouched",
          read_bytes(delta_kit) == delta_before, "kit bytes identical")

    applied, lines = updater.apply_program(home, "prog_zeta.py")
    check("apply: in-sync program has nothing to apply",
          not applied and any("nothing to apply" in line
                              for line in lines),
          " | ".join(lines))
    applied, lines = updater.apply_program(home, "updater.py")
    check("apply: the Updater refuses to update itself",
          not applied and any("does not update itself" in line
                              for line in lines),
          " | ".join(lines))

    applied, lines = updater.apply_program(home, "prog_alpha.py")
    check("apply: clean candidate lands", applied, " | ".join(lines))
    sandbox_alpha = os.path.join(home["sandbox"], "prog_alpha.py")
    check("apply: kit bytes now equal sandbox bytes",
          read_bytes(alpha_kit) == read_bytes(sandbox_alpha),
          "byte compare")
    entries = updater.load_ledger(home)
    live = updater.live_entry(entries, "prog_alpha.py", "kit")
    check("apply: ledger records the new version live",
          live is not None and live["version"] == "v2",
          f"live kit record: {live}")
    superseded = [entry for entry in entries
                  if entry["artifact"] == "prog_alpha.py"
                  and entry["version"] == "v1"
                  and entry["status"] == "superseded"]
    check("apply: old version superseded on the record, not erased",
          len(superseded) == 1, f"{len(superseded)} superseded v1 rows")
    zip_path = os.path.join(home["kit"], "the-jacket.zip")
    with zipfile.ZipFile(zip_path) as archive:
        names = archive.namelist()
        bad_entry = archive.testzip()
    check("apply: zip rebuilt carrying the updated program",
          "prog_alpha.py" in names and bad_entry is None,
          f"{len(names)} entries, testzip {bad_entry}")
    log_path = os.path.join(home["sandbox"], "updater-log.jsonl")
    logged = open(log_path, encoding="utf-8").read()
    check("apply: update written to the updater log",
          "prog_alpha.py" in logged and "v2" in logged,
          "log contains the apply entry")

    scratch_two = tempfile.mkdtemp(prefix="updater-estate-two-")
    epsilon_text = program_text("prog_epsilon.py", "epsilon new")
    epsilon_text = epsilon_text.replace(
        "import sys\n", "import sys\nimport prog_alpha\n", 1)
    programs_two = {
        "prog_alpha.py": alpha_spec,
        "prog_epsilon.py": (epsilon_text,
                            program_text("prog_epsilon.py",
                                         "epsilon old"),
                            SUITE_PASS, "sandbox"),
    }
    home_two = build_estate(scratch_two, programs_two)
    point_env(home_two)
    order = updater.dependency_order(
        home_two, ["prog_epsilon.py", "prog_alpha.py"])
    check("dependency order: imported program updates first",
          order == ["prog_alpha.py", "prog_epsilon.py"], str(order))
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        outcome = updater.main(["apply-all"])
    output = buffer.getvalue()
    check("apply-all: both candidates applied in order",
          outcome == 0 and "2 applied, 0 refused" in output,
          output.strip().splitlines()[-1] if output.strip() else "")
    entries_two = updater.load_ledger(home_two)
    epsilon_live = updater.live_entry(entries_two, "prog_epsilon.py",
                                      "kit")
    check("apply-all: dependent program recorded live at v2",
          epsilon_live is not None
          and epsilon_live["version"] == "v2",
          f"epsilon live: {epsilon_live}")

    print(f"\n{'ALL PASS' if not failures else 'FAILURES: ' + str(failures)}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
