#!/usr/bin/env python3
"""THE UPDATER (David, 2026-12-25: "Write the code for software
update — right to code") — the system's own software-update arm.
Tonight the kit editions were synced by hand, crew by crew; the
Updater mechanizes that work under law: it surveys the three homes
of every program, and an improvement becomes the live kit version
only after it survives the whole gauntlet — starting with a bounce
off DO WHAT'S RIGHT (right.py), because an update is an action like
any other and no action proceeds on its own say-so.

THE THREE HOMES of a program: the sandbox original (where it is
built), the kit edition (~/workspace/your_files/the-jacket/, what
ships), and the hub release state (versions.json's github records —
the kit repo's releases). GitHub upload is NOT part of an update:
releases remain their own step, and the Updater's world ends at the
kit folder + the ledger.

SURVEY states, one per program, every line carrying its references
(sha256 prefixes, mtimes, ledger entries):
  IN SYNC       — sandbox and kit byte-identical.
  SANDBOX AHEAD — the files differ and the sandbox copy is newer:
                  an improvement not yet packaged.
  KIT AHEAD     — the files differ and the KIT copy is newer: the
                  kit was edited without the sandbox. An anomaly,
                  flagged — apply refuses to touch it.
  HUB BEHIND    — printed beside the row when the packaged state
                  postdates the last hub release on record.
  SANDBOX ONLY / KIT ONLY — the program lives in one home only.

THE GAUNTLET (per update, in order; every gate must pass):
  1. THE RIGHT BOUNCE — right.py bounce "update <program> to its
     sandbox version in the kit" must return RIGHT. Any other
     verdict HELDS the update with the verdict and its citation.
  2. THE CANDIDATE'S OWN SUITE passes (no suite on record = the
     gauntlet cannot prove the candidate = REFUSED, named).
  3. READABILITY CLEAN on the candidate (readability.py's check).
  4. THE MUTATION SPOT-CHECK (mutation_pass.py, where a suite
     exists): a WEAK suite refuses the update — the suite cannot
     prove the candidate survives faults. Where the pass cannot
     run at all, the gate is skipped as NOT-RUN, named, never
     silently passed.
  5. BACKWARD COMPAT — the candidate still answers its CLI: a
     no-argument run in an empty folder ends without a traceback.
NO DOWNWARD UPDATES, structural: the candidate's measured state
(suite result, readability gap count) is compared against the live
kit copy's measured state; worse on either axis = REFUSED as a
downward update, whatever the survey said. Stick with what works.
A failed gate leaves the live version byte-untouched.

APPLY copies the proven candidate (and its suite) into the kit
folder, rebuilds the-jacket.zip from the current kit state (the
Medic's membership rule), records the new version in versions.json
(the old kit record is superseded on the record, never erased),
and writes the update into updater-log.jsonl (hash-chained through
chainlog when importable). APPLY-ALL walks the SANDBOX AHEAD list
in dependency order — imports among the set decide; a program's
dependencies update before it.

SELF-LIMIT, stated plainly: the Updater does not update itself.
Its own kit edition was placed by hand in its first run, and
`apply updater.py` refuses by construction — the arm that moves
every other version does not move its own.

Run: updater.py survey
     updater.py apply <program.py>
     updater.py apply-all
Homes can be overridden for tests: UPDATER_SANDBOX, UPDATER_KIT,
UPDATER_LEDGER.
Exit codes: 0 = clean / applied, 1 = refusals or anomalies on
record, 2 = NOT-RUN / usage.
"""
import ast
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import zipfile
from datetime import datetime
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.expanduser("~")
DEFAULT_SANDBOX = os.path.join(HOME, "workspace", "sandbox")
DEFAULT_KIT = os.path.join(HOME, "workspace", "your_files", "the-jacket")
SELF_NAME = "updater.py"
ZIP_EXTENSIONS = {".py", ".md", ".json", ".png"}
KIT_ALIASES = {"gate.py": "gatekeeper.py", "dog.py": "patrol.py",
               "rabbit.py": "multiplatform.py"}


def homes():
    sandbox = os.environ.get("UPDATER_SANDBOX", DEFAULT_SANDBOX)
    kit = os.environ.get("UPDATER_KIT", DEFAULT_KIT)
    ledger = os.environ.get("UPDATER_LEDGER",
                             os.path.join(sandbox, "versions.json"))
    return {"sandbox": sandbox, "kit": kit, "ledger": ledger}


def sha_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def stamp_of(path):
    moment = datetime.fromtimestamp(os.path.getmtime(path),
                                    ZoneInfo("America/New_York"))
    return moment.isoformat(timespec="seconds")


def load_ledger(home):
    try:
        with open(home["ledger"], encoding="utf-8") as handle:
            entries = json.load(handle)
    except (OSError, json.JSONDecodeError):
        return None
    return entries if isinstance(entries, list) else None


def live_entry(entries, artifact, venue):
    if not entries:
        return None
    found = None
    for entry in entries:
        if (entry.get("artifact") == artifact
                and entry.get("venue") == venue
                and entry.get("status") == "live"):
            found = entry
    return found


def today():
    return datetime.now(ZoneInfo("America/New_York")).date().isoformat()


def test_name_for(program):
    return program[:-3] + "_test.py"


def collect_programs(home):
    """Map program name -> {sandbox, kit, kit_file} paths (None-safe)."""
    programs = {}
    if os.path.isdir(home["sandbox"]):
        for name in sorted(os.listdir(home["sandbox"])):
            if name.endswith(".py") and not name.endswith("_test.py"):
                programs[name] = {
                    "sandbox": os.path.join(home["sandbox"], name),
                    "kit": None, "kit_file": KIT_ALIASES.get(name, name)}
    if os.path.isdir(home["kit"]):
        reverse = {kit_file: name for name, kit_file in KIT_ALIASES.items()}
        for name in sorted(os.listdir(home["kit"])):
            if not name.endswith(".py") or name.endswith("_test.py"):
                continue
            program = reverse.get(name, name)
            if program not in programs:
                programs[program] = {"sandbox": None, "kit": None,
                                     "kit_file": name}
            programs[program]["kit"] = os.path.join(home["kit"], name)
    return programs


def file_state(sandbox_path, kit_path):
    """Compare one file across the two homes."""
    if sandbox_path and not os.path.exists(sandbox_path):
        sandbox_path = None
    if kit_path and not os.path.exists(kit_path):
        kit_path = None
    if sandbox_path and kit_path:
        if sha_of(sandbox_path) == sha_of(kit_path):
            return "IN SYNC", "identical sha"
        if os.path.getmtime(sandbox_path) > os.path.getmtime(kit_path):
            return "SANDBOX AHEAD", "sandbox newer"
        if os.path.getmtime(kit_path) > os.path.getmtime(sandbox_path):
            return "KIT AHEAD", "kit newer — ANOMALY"
        return "DIVERGED", "same mtime, different bytes — ANOMALY"
    if sandbox_path:
        return "SANDBOX ONLY", "no kit edition"
    if kit_path:
        return "KIT ONLY", "no sandbox original"
    return "ABSENT", "in neither home"


def survey_rows(home, entries):
    programs = collect_programs(home)
    hub = live_entry(entries, "the-jacket-muse", "github")
    rows = []
    for name in sorted(programs):
        info = programs[name]
        state, detail = file_state(info["sandbox"], info["kit"])
        kit_test = None
        if info["kit"]:
            kit_test = os.path.join(home["kit"],
                                    test_name_for(info["kit_file"]))
        sandbox_test = None
        if info["sandbox"]:
            sandbox_test = os.path.join(home["sandbox"],
                                        test_name_for(name))
        test_state, test_detail = file_state(sandbox_test, kit_test)
        kit_record = live_entry(entries, name, "kit")
        hub_state = "no hub record"
        if hub:
            hub_state = f"hub at {hub.get('version')} ({hub.get('date')})"
            if kit_record and kit_record.get("date", "") > hub.get("date", ""):
                hub_state = "HUB BEHIND — packaged after the last release"
            if state == "SANDBOX AHEAD":
                hub_state = "HUB BEHIND — improvement not yet released"
        rows.append({"program": name, "state": state, "detail": detail,
                     "test_state": test_state, "test_detail": test_detail,
                     "kit_record": kit_record, "hub_state": hub_state,
                     "sandbox": info["sandbox"], "kit": info["kit"],
                     "kit_file": info["kit_file"]})
    return rows, hub


def print_survey(rows, hub):
    counts = {}
    for row in rows:
        counts[row["state"]] = counts.get(row["state"], 0) + 1
    print(f"SURVEY — {len(rows)} programs across sandbox / kit / hub")
    if hub:
        print(f"hub release on record: the-jacket-muse "
              f"{hub.get('version')} ({hub.get('date')}) — {hub.get('evidence')}")
    else:
        print("hub release on record: NOT-RUN — no live github record "
              "for the-jacket-muse in the ledger")
    for row in rows:
        parts = [f"{row['program']}: {row['state']} ({row['detail']})"]
        if row["sandbox"]:
            parts.append(f"sandbox sha {sha_of(row['sandbox'])[:12]} "
                         f"@ {stamp_of(row['sandbox'])}")
        if row["kit"]:
            parts.append(f"kit sha {sha_of(row['kit'])[:12]} "
                         f"@ {stamp_of(row['kit'])}")
        if row["kit_record"]:
            parts.append(f"ledger kit {row['kit_record'].get('version')} "
                         f"live ({row['kit_record'].get('date')})")
        if row["test_state"] not in ("ABSENT", "IN SYNC"):
            parts.append(f"suite: {row['test_state']} "
                         f"({row['test_detail']})")
        parts.append(row["hub_state"])
        print("  " + " | ".join(parts))
    summary = ", ".join(f"{state} {counts[state]}" for state in sorted(counts))
    print(f"states: {summary}")
    anomalies = counts.get("KIT AHEAD", 0) + counts.get("DIVERGED", 0)
    return 1 if anomalies else 0


def run_process(arguments, cwd, timeout, env=None):
    try:
        done = subprocess.run(arguments, cwd=cwd, timeout=timeout,
                              capture_output=True, text=True, env=env)
        return done.returncode, done.stdout, done.stderr
    except subprocess.TimeoutExpired:
        return None, "", f"timed out after {timeout}s"
    except OSError as problem:
        return None, "", f"could not run: {problem}"


def suite_result(test_path, cwd):
    """(state, detail): pass / fail / none for one suite file."""
    if not test_path or not os.path.exists(test_path):
        return "none", "no suite on record"
    code, out, err = run_process([sys.executable, test_path], cwd, 300)
    if code == 0:
        return "pass", "suite exit 0"
    tail = (err or out).strip().splitlines()
    return "fail", f"suite exit {code}: {tail[-1][:100] if tail else ''}"


def load_module_from(path, module_name):
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        return None
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception:
        return None
    return module


def readability_gaps(home, path):
    """Gap list for one file, or None when the checker is unavailable."""
    candidates = [os.path.join(home["sandbox"], "readability.py"),
                  os.path.join(HERE, "readability.py")]
    for candidate in candidates:
        if os.path.exists(candidate):
            module = load_module_from(candidate, "updater_readability")
            if module is not None:
                return module.check(path)
    return None


def bounce_verdict(home, action):
    """(verdict, deciding lines) from right.py; verdict None = NOT-RUN."""
    right_path = os.path.join(home["sandbox"], "right.py")
    if not os.path.exists(right_path):
        return None, "NOT-RUN: right.py not found beside the sandbox home"
    code, out, err = run_process([sys.executable, right_path, "bounce",
                                  action], home["sandbox"], 180)
    verdict = None
    deciding = ""
    for line in out.splitlines():
        if line.startswith("VERDICT:"):
            verdict = line.split(":", 1)[1].strip()
        if line.startswith("CITATION:"):
            deciding = line.strip()
    if verdict is None:
        return None, f"NOT-RUN: right.py gave no verdict (exit {code})"
    return verdict, deciding or "citation line absent from the bounce"


def mutation_result(home, program):
    """(state, detail): strong / weak / not-run for the spot-check."""
    pass_path = os.path.join(home["sandbox"], "mutation_pass.py")
    suite = test_name_for(program)
    if not os.path.exists(pass_path):
        return "not-run", "NOT-RUN: mutation_pass.py unavailable"
    if not os.path.exists(os.path.join(home["sandbox"], suite)):
        return "not-run", f"NOT-RUN: no suite {suite} to mutate against"
    code, out, err = run_process(
        [sys.executable, pass_path, "--source", home["sandbox"],
         "--only", suite, "--max-mutants", "3", "--timeout", "30"],
        home["sandbox"], 600)
    if code == 0:
        return "strong", "mutation pass: suite strong on sampled mutants"
    if code == 1:
        return "weak", "mutation pass: suite WEAK or baseline-failed " \
                       "on sampled mutants"
    return "not-run", f"NOT-RUN: mutation pass exit {code}"


def smoke_result(path):
    """The candidate answers its CLI: a no-argument run in its own
    home folder (its real CLI context, sibling imports intact) ends
    without a traceback and inside the house exit-code contract."""
    home_dir = os.path.dirname(path)
    env = dict(os.environ)
    env["PYTHONPATH"] = home_dir + os.pathsep + env.get("PYTHONPATH", "")
    code, out, err = run_process([sys.executable, path], home_dir, 60,
                                 env=env)
    if code is None:
        return False, f"smoke run failed: {err.strip()[:100]}"
    if "Traceback" in err:
        tail = err.strip().splitlines()
        return False, f"smoke traceback: {tail[-1][:100] if tail else ''}"
    if code not in (0, 1, 2):
        return False, f"smoke exit {code} — outside the CLI contract"
    return True, f"smoke exit {code}, no traceback"


def measured_state(home, program, program_path, home_dir):
    """(suite_state, suite_detail, gaps) for downward comparison."""
    suite_name = program
    if home_dir == home["kit"]:
        suite_name = KIT_ALIASES.get(program, program)
    state, detail = suite_result(
        os.path.join(home_dir, test_name_for(suite_name)), home_dir)
    gaps = readability_gaps(home, program_path)
    return state, detail, gaps


def gauntlet(home, program):
    """Run every gate for one SANDBOX AHEAD candidate.

    Returns (passed, lines, stats) — stats carries the candidate's
    measured suite/gaps for the record."""
    lines = []
    info = collect_programs(home).get(program)
    if info is None or not info["sandbox"] or not info["kit"]:
        return False, [f"{program}: not a two-home program — "
                       "nothing to update"], {}
    action = f"update {program} to its sandbox version in the kit"
    verdict, deciding = bounce_verdict(home, action)
    if verdict != "RIGHT":
        shown = verdict if verdict else "NOT-RUN"
        lines.append(f"gate 1 RIGHT bounce: HELD — verdict {shown} "
                     f"({deciding})")
        return False, lines, {}
    lines.append(f"gate 1 RIGHT bounce: RIGHT ({deciding})")
    cand_suite, cand_detail, cand_gaps = measured_state(
        home, program, info["sandbox"], home["sandbox"])
    live_suite, live_detail, live_gaps = measured_state(
        home, program, info["kit"], home["kit"])
    if cand_suite == "none":
        lines.append(f"gate 2 suite: REFUSED — {cand_detail}; the "
                     "gauntlet cannot prove a candidate with no suite")
        return False, lines, {}
    if cand_suite != "pass":
        lines.append(f"gate 2 suite: REFUSED — {cand_detail}")
        return False, lines, {}
    lines.append(f"gate 2 suite: pass ({cand_detail})")
    if cand_gaps is None:
        lines.append("gate 3 readability: NOT-RUN — readability.py "
                     "unavailable; the update cannot be proven clean")
        return False, lines, {}
    if live_gaps is not None and len(cand_gaps) > len(live_gaps):
        lines.append(f"DOWNWARD REFUSED — candidate carries "
                     f"{len(cand_gaps)} readability gaps vs the live "
                     f"kit copy's {len(live_gaps)}")
        return False, lines, {}
    if live_suite == "pass" and cand_suite != "pass":
        lines.append("DOWNWARD REFUSED — live suite passes, "
                     "candidate's does not")
        return False, lines, {}
    if cand_gaps:
        lines.append(f"gate 3 readability: REFUSED — {len(cand_gaps)} "
                     f"gaps, first: {cand_gaps[0]}")
        return False, lines, {}
    lines.append("gate 3 readability: CLEAN (0 gaps; live copy "
                 f"carries {len(live_gaps) if live_gaps is not None else 'unknown'})")
    mut_state, mut_detail = mutation_result(home, program)
    if mut_state == "weak":
        lines.append(f"gate 4 mutation: REFUSED — {mut_detail}")
        return False, lines, {}
    lines.append(f"gate 4 mutation: {mut_state} — {mut_detail}")
    smoke_ok, smoke_detail = smoke_result(info["sandbox"])
    if not smoke_ok:
        lines.append(f"gate 5 smoke: REFUSED — {smoke_detail}")
        return False, lines, {}
    lines.append(f"gate 5 smoke: pass ({smoke_detail})")
    stats = {"suite": cand_suite, "gaps": len(cand_gaps),
             "mutation": mut_state}
    return True, lines, stats


def next_version(old_version):
    if old_version:
        match = re.fullmatch(r"v(\d+)", old_version)
        if match:
            return f"v{int(match.group(1)) + 1}"
    return "v1"


def kit_root_files(kit):
    names = []
    for name in sorted(os.listdir(kit)):
        full = os.path.join(kit, name)
        if not os.path.isfile(full) or name == "the-jacket.zip":
            continue
        if name.startswith(".") or name.startswith("media-generation-"):
            continue
        if os.path.splitext(name)[1] in ZIP_EXTENSIONS:
            names.append(name)
    return names


def rebuild_zip(kit):
    zip_path = os.path.join(kit, "the-jacket.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in kit_root_files(kit):
            archive.write(os.path.join(kit, name), name)
    return len(kit_root_files(kit))


def append_ledger(home, records):
    entries = load_ledger(home)
    if entries is None:
        return False
    entries.extend(records)
    with open(home["ledger"], "w", encoding="utf-8") as handle:
        json.dump(entries, handle, indent=1)
    return True


def log_update(home, payload):
    log_path = os.path.join(home["sandbox"], "updater-log.jsonl")
    text = json.dumps(payload, sort_keys=True)
    chainlog = None
    chain_path = os.path.join(home["sandbox"], "chainlog.py")
    if os.path.exists(chain_path):
        chainlog = load_module_from(chain_path, "updater_chainlog")
    if chainlog is not None:
        chainlog.append_entry(log_path, text)
    else:
        with open(log_path, "a", encoding="utf-8") as handle:
            handle.write(text + "\n")
    return log_path


def apply_program(home, program):
    """Gauntlet + apply for one program. Returns (applied, lines)."""
    lines = []
    if program == SELF_NAME:
        return False, [f"{program}: REFUSED — the Updater does not "
                       "update itself; its editions are placed by hand"]
    info = collect_programs(home).get(program)
    if info is None or not info["sandbox"]:
        return False, [f"{program}: NOT-RUN — no sandbox original"]
    if not info["kit"]:
        return False, [f"{program}: NOT-RUN — no kit edition to update"]
    state, detail = file_state(info["sandbox"], info["kit"])
    if state != "SANDBOX AHEAD":
        return False, [f"{program}: nothing to apply — survey state "
                       f"{state} ({detail})"]
    passed, gate_lines, stats = gauntlet(home, program)
    lines.extend(gate_lines)
    if not passed:
        lines.append(f"{program}: REFUSED — live kit version untouched")
        return False, lines
    entries = load_ledger(home)
    old_record = live_entry(entries, program, "kit")
    old_version = old_record.get("version") if old_record else None
    new_version = next_version(old_version)
    old_sha = sha_of(info["kit"])
    new_sha = sha_of(info["sandbox"])
    for source_name, target_name in (
            (program, info["kit_file"]),
            (test_name_for(program), test_name_for(info["kit_file"]))):
        source = os.path.join(home["sandbox"], source_name)
        if os.path.exists(source):
            target = os.path.join(home["kit"], target_name)
            with open(source, "rb") as reader:
                payload = reader.read()
            with open(target, "wb") as writer:
                writer.write(payload)
    zip_count = rebuild_zip(home["kit"])
    evidence = (f"updater apply {today()}: gauntlet passed "
                f"(suite {stats.get('suite')}, readability gaps "
                f"{stats.get('gaps')}, mutation {stats.get('mutation')}); "
                f"kit sha {old_sha[:12]} -> sandbox sha {new_sha[:12]}")
    records = []
    if old_record:
        records.append({"artifact": program, "version": old_version,
                        "venue": "kit", "date": today(),
                        "status": "superseded",
                        "evidence": f"superseded by {new_version} — "
                                    + evidence})
    records.append({"artifact": program, "version": new_version,
                    "venue": "kit", "date": today(), "status": "live",
                    "evidence": evidence})
    if not append_ledger(home, records):
        lines.append(f"{program}: APPLIED to kit but the ledger was "
                     "unwritable — record the update by hand")
        return False, lines
    log_update(home, {"action": "apply", "program": program,
                      "from_version": old_version,
                      "to_version": new_version,
                      "old_sha": old_sha, "new_sha": new_sha,
                      "zip_entries": zip_count, "date": today()})
    lines.append(f"{program}: APPLIED — kit now {new_version} "
                 f"(sha {new_sha[:12]}), zip rebuilt at {zip_count} "
                 "entries, ledger + updater log recorded")
    return True, lines


def imports_within(path, stems, own_name):
    """Program names (from stems) that one file imports."""
    found = set()
    try:
        tree = ast.parse(open(path, encoding="utf-8").read())
    except (OSError, SyntaxError):
        return found
    modules = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.append(node.module)
    for module in modules:
        target = stems.get(module.split(".")[0])
        if target and target != own_name:
            found.add(target)
    return found


def dependency_order(home, programs):
    """Topological order: a program's imports within the set first."""
    stems = {name[:-3]: name for name in programs}
    deps = {}
    for name in programs:
        path = os.path.join(home["sandbox"], name)
        deps[name] = imports_within(path, stems, name)
    ordered = []
    remaining = dict(deps)
    while remaining:
        ready = sorted(name for name, needs in remaining.items()
                       if not (needs & set(remaining)))
        if not ready:
            ordered.extend(sorted(remaining))
            break
        for name in ready:
            ordered.append(name)
            del remaining[name]
    return ordered


def main(arguments):
    home = homes()
    if not arguments:
        print("NOT-RUN: usage — survey | apply <program.py> | apply-all")
        return 2
    command = arguments[0]
    entries = load_ledger(home)
    if command == "survey":
        if entries is None:
            print(f"NOT-RUN: ledger unreadable at {home['ledger']}")
            return 2
        rows, hub = survey_rows(home, entries)
        return print_survey(rows, hub)
    if command == "apply" and len(arguments) == 2:
        applied, lines = apply_program(home, arguments[1])
        for line in lines:
            print(line)
        return 0 if applied else 1
    if command == "apply-all":
        rows, hub = survey_rows(home, entries)
        ahead = [row["program"] for row in rows
                 if row["state"] == "SANDBOX AHEAD"]
        if not ahead:
            print("apply-all: no SANDBOX AHEAD candidates on the survey")
            return 0
        ordered = dependency_order(home, ahead)
        print(f"apply-all: {len(ordered)} candidates in dependency "
              f"order: {', '.join(ordered)}")
        failures = 0
        for program in ordered:
            applied, lines = apply_program(home, program)
            for line in lines:
                print(line)
            if not applied:
                failures += 1
        print(f"apply-all done: {len(ordered) - failures} applied, "
              f"{failures} refused/held")
        return 1 if failures else 0
    print("NOT-RUN: usage — survey | apply <program.py> | apply-all")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
