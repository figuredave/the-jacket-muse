#!/usr/bin/env python3
"""PROJECT SANDBOX — the estate-wide failure sweep + repair run
(David's order, 2026-12-25 23:30: "Is anything failed in the sandbox —
try to fix it and write the code. Call it Project Sandbox." Built under
the FIX YOURSELF rule: self-repair is a standing duty, not a request.)

The sweep inventories every program in the two homes (the sandbox and
the kit folder) from code-inventory.md's estate plus the disk itself,
and verdicts each one:

  HEALTHY       compiles, its test suite runs green where one exists,
                readability CLEAN.
  FAILING-CODE  a compile, test, or readability failure in the program
                itself.
  FAILING-DATA  the program is sound; the registry/data it keeps is
                stale, drifted, or missing (estate-level probes: the
                Program Unity manifest, the Version Ledger).
  NOT-RUN       cannot be exercised headlessly — named with the reason
                (missing third-party dependency, timeout), never
                guessed at and never read as healthy.

THE FIX PASS (the Tactic Rule binds: a failed fix changes tactic,
never repeats):
  twin-drift    a program failing in one home whose same-named twin in
                the other home is fully healthy, with identical suite
                bytes, is resynced from the healthy twin and re-gated.
  manifest      the Unity manifest is rebuilt with unity's own tooling
                (unity.py build) and re-verified.
  Anything else failing stays STUCK, with its attempts recorded, or
  OWED, with the owner named. Law files, gate readings, and anything
  governance-class are NEVER touched — listed only.

Usage:
  project_sandbox.py [--sandbox DIR] [--kit DIR] [--report PATH]
                     [--no-fix] [--timeout SECONDS] [--no-mutation]
Exit: 0 = estate healthy after the fix pass; 1 = failures remain
(STUCK or OWED); 2 = NOT-RUN (an estate home is missing).
"""
import hashlib
import json
import os
import py_compile
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_SANDBOX = HERE
DEFAULT_KIT = os.path.expanduser("~/workspace/your_files/the-jacket")
DEFAULT_REPORT = os.path.join(HERE, "project-sandbox-report.md")
SUITE_TIMEOUT = 120

CLASSES = ("HEALTHY", "FAILING-CODE", "FAILING-DATA", "NOT-RUN")


def list_py_files(home):
    if not os.path.isdir(home):
        return None
    return sorted(name for name in os.listdir(home)
                  if name.endswith(".py")
                  and os.path.isfile(os.path.join(home, name)))


def pair_suites(programs, files):
    """{program_name: [suite_names]} — exact stem match first, then the
    longest program stem that prefixes the suite stem (balance_tiers
    tests balance; owl_hash tests owl). Every *_test.py is accounted
    for; a suite with no program is returned under None."""
    suites = {}
    orphans = []
    program_stems = {name[:-3]: name for name in programs}
    for name in files:
        if not name.endswith("_test.py"):
            continue
        stem = name[:-len("_test.py")]
        if stem in program_stems:
            suites.setdefault(program_stems[stem], []).append(name)
            continue
        candidates = [s for s in program_stems if stem.startswith(s + "_")]
        if candidates:
            best = max(candidates, key=len)
            suites.setdefault(program_stems[best], []).append(name)
        else:
            orphans.append(name)
    return suites, orphans


def compile_check(path, ward):
    cfile = os.path.join(ward, "compiled.pyc")
    try:
        py_compile.compile(path, cfile=cfile, doraise=True)
        return True, ""
    except py_compile.PyCompileError as error:
        return False, str(error).strip().splitlines()[-1][:300]


def sibling_stems(home):
    return {name[:-3] for name in list_py_files(home) or []}


def run_suite(home, suite_name, timeout):
    """(verdict, detail): verdict in green / failed / not-run."""
    path = os.path.join(home, suite_name)
    try:
        done = subprocess.run([sys.executable, path], cwd=home,
                              capture_output=True, text=True,
                              timeout=timeout)
    except subprocess.TimeoutExpired:
        return "not-run", f"suite timed out after {timeout}s"
    output = (done.stdout or "") + (done.stderr or "")
    if done.returncode == 0:
        tail = output.strip().splitlines()
        return "green", (tail[-1][:160] if tail else "exit 0")
    missing = re.search(r"ModuleNotFoundError: No module named '([^']+)'",
                        output)
    if missing and missing.group(1).split(".")[0] not in sibling_stems(home):
        return "not-run", f"missing dependency '{missing.group(1)}'"
    tail = [line for line in output.strip().splitlines() if line.strip()]
    detail = " | ".join(tail[-2:])[:300] if tail else f"exit {done.returncode}"
    return "failed", detail


def readability_map(home, names):
    """{file_name: (clean_bool, detail)} via the home's readability.py
    (falling back to this sweeper's own home). None if no checker."""
    checker = os.path.join(home, "readability.py")
    if not os.path.exists(checker):
        checker = os.path.join(HERE, "readability.py")
    if not os.path.exists(checker) or not names:
        return None
    done = subprocess.run([sys.executable, checker] +
                          [os.path.join(home, n) for n in names],
                          capture_output=True, text=True, timeout=600)
    verdicts = {}
    for line in done.stdout.splitlines():
        match = re.match(r"(CLEAN|GAP) (\S+):?\s?(.*)", line)
        if match:
            verdicts[match.group(2)] = (match.group(1) == "CLEAN",
                                        match.group(3)[:200])
    return verdicts


def defines_self_check(path):
    try:
        text = open(path, encoding="utf-8", errors="replace").read()
    except OSError:
        return False
    return bool(re.search(r"def (check|status|health)\b", text)
                or re.search(r"^\s+\S+\.py (check|status|health)\b",
                             text, re.M))


def check_program(home, name, suite_names, readable, ward, timeout):
    """One program's verdict entry: compile, suites, readability."""
    path = os.path.join(home, name)
    entry = {"home": home, "name": name, "suites": suite_names,
             "self_check": defines_self_check(path),
             "problems": [], "notes": []}
    ok, error = compile_check(path, ward)
    if not ok:
        entry["problems"].append(("compile", error))
    suite_blocked = False
    for suite in suite_names:
        verdict, detail = run_suite(home, suite, timeout)
        if verdict == "failed":
            entry["problems"].append((f"suite {suite}", detail))
        elif verdict == "not-run":
            suite_blocked = True
            entry["notes"].append(f"suite {suite} NOT-RUN: {detail}")
        else:
            entry["notes"].append(f"suite {suite}: {detail}")
    if readable is not None:
        for target in [name] + suite_names:
            clean, detail = readable.get(target, (None, ""))
            if clean is False:
                entry["problems"].append((f"readability {target}", detail))
    if entry["problems"]:
        entry["class"] = "FAILING-CODE"
    elif suite_blocked:
        entry["class"] = "NOT-RUN"
    else:
        entry["class"] = "HEALTHY"
        if not suite_names:
            entry["notes"].append("no suite on record — compile + "
                                  "readability only")
    return entry


def sweep_home(home, timeout):
    """Verdict every program in one home. Returns (entries, orphans)."""
    files = list_py_files(home)
    if files is None:
        return None, []
    programs = [n for n in files if not n.endswith("_test.py")]
    suites, orphans = pair_suites(programs, files)
    read_names = programs + [s for group in suites.values() for s in group]
    readable = readability_map(home, read_names)
    entries = []
    with tempfile.TemporaryDirectory() as ward:
        for name in programs:
            entries.append(check_program(home, name, suites.get(name, []),
                                         readable, ward, timeout))
    return entries, orphans


def probe_manifest(home):
    """Program Unity drift, read by the Manifest Verifier itself."""
    verifier = os.path.join(home, "manifest_verifier.py")
    if not os.path.exists(verifier):
        return None
    done = subprocess.run([sys.executable, verifier, "check"], cwd=home,
                          capture_output=True, text=True, timeout=300)
    match = re.search(r"(\d+) registered-but-missing, "
                      r"(\d+) present-but-unregistered", done.stdout)
    if not match:
        return {"error": "verifier output unparseable"}
    return {"registered_missing": int(match.group(1)),
            "present_unregistered": int(match.group(2))}


def probe_versions(home):
    """Version Ledger flags, read by versions.py check itself."""
    versions = os.path.join(home, "versions.py")
    if not os.path.exists(versions):
        return None
    done = subprocess.run([sys.executable, versions, "check"], cwd=home,
                          capture_output=True, text=True, timeout=300)
    flags = [line[6:] for line in done.stdout.splitlines()
             if line.startswith("FLAG: ")]
    return {"flags": flags}


def mutation_verdict(sandbox, kit):
    """The Mutation Pass on the Magnet — the known weak suite, measured
    by its own opposite. Runs against the kit home, as the pass does."""
    passer = os.path.join(sandbox, "mutation_pass.py")
    if not os.path.exists(passer) or not os.path.isdir(kit):
        return None
    done = subprocess.run([sys.executable, passer, "--source", kit,
                           "--only", "magnet.py"],
                          capture_output=True, text=True, timeout=900)
    match = re.search(r"(STRONG|WEAK): magnet_test\.py killed "
                      r"(\d+)/(\d+) mutants", done.stdout)
    if not match:
        return {"error": (done.stdout + done.stderr).strip()[-200:]}
    survivors = [line.strip() for line in done.stdout.splitlines()
                 if "SURVIVED:" in line]
    return {"verdict": match.group(1), "killed": int(match.group(2)),
            "total": int(match.group(3)), "survivors": survivors}


def file_hash(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def fix_twin_drift(entry, homes_entries):
    """Resync a failing program from its healthy same-named twin.
    Returns (fixed_bool, attempt_note)."""
    name = entry["name"]
    for other_home, other_entries in homes_entries.items():
        if other_home == entry["home"]:
            continue
        twin = next((e for e in other_entries if e["name"] == name), None)
        if twin is None or twin["class"] != "HEALTHY":
            continue
        source = os.path.join(other_home, name)
        target = os.path.join(entry["home"], name)
        if file_hash(source) == file_hash(target):
            return False, "twin is byte-identical — drift is not the cause"
        same_suites = all(
            os.path.exists(os.path.join(entry["home"], s))
            and file_hash(os.path.join(entry["home"], s))
            == file_hash(os.path.join(other_home, s))
            for s in twin["suites"])
        if twin["suites"] and not same_suites:
            return False, "suite bytes differ between homes — gate differs"
        backup = target + ".pre-sandbox-fix"
        shutil.copy2(target, backup)
        shutil.copy2(source, target)
        entries, _ = sweep_home(entry["home"], SUITE_TIMEOUT)
        healed = next((e for e in entries if e["name"] == name), None)
        if healed and healed["class"] == "HEALTHY":
            os.remove(backup)
            return True, f"resynced from healthy twin in {other_home}"
        shutil.copy2(backup, target)
        os.remove(backup)
        return False, "resync did not turn the suite green — reverted"
    return False, "no healthy twin in the other home"


def fix_manifest(home):
    """Rebuild the Unity manifest with unity's own tooling, re-verify.
    Returns (before, after, note)."""
    before = probe_manifest(home)
    unity = os.path.join(home, "unity.py")
    if before is None or not os.path.exists(unity):
        return before, before, "unity tooling absent — cannot rebuild"
    subprocess.run([sys.executable, unity, "build"], cwd=home,
                   capture_output=True, text=True, timeout=300)
    after = probe_manifest(home)
    return before, after, "rebuilt with unity.py build; re-verified"


def probe_manifest_item(sandbox, drift, do_fix, result):
    """The Unity manifest as one FAILING-DATA item, with its fix."""
    item = {"item": "unity.json — Program Unity manifest",
            "class": "FAILING-DATA", "detail": drift}
    if do_fix:
        before, after, note = fix_manifest(sandbox)
        item["fix_attempt"] = note
        item["before"], item["after"] = before, after
        after_total = (after["registered_missing"]
                       + after["present_unregistered"])
        if after_total == 0:
            item["outcome"] = "FIXED"
        else:
            item["outcome"] = "OWED"
            result["owed"].append(
                {"item": item["item"], "owner": "city registry "
                 "(city-roles.json curation — David's city law "
                 "decides citizenship)",
                 "reason": f"manifest still drifts after rebuild: {after}"})
    result["data"].append(item)


def probe_data(sandbox, do_fix, result):
    """Estate-level registry probes: Unity manifest, Version Ledger."""
    drift = probe_manifest(sandbox)
    if drift and "error" not in drift:
        total = drift["registered_missing"] + drift["present_unregistered"]
        if total:
            probe_manifest_item(sandbox, drift, do_fix, result)
    ledger = probe_versions(sandbox)
    if ledger and ledger["flags"]:
        result["data"].append(
            {"item": "versions.json — Version Ledger flags",
             "class": "FAILING-DATA", "detail": ledger,
             "outcome": "OWED"})
        for flag in ledger["flags"]:
            result["owed"].append(
                {"item": f"Version Ledger flag: {flag}",
                 "owner": "David",
                 "reason": "the ledger reads true; resolving the flag is "
                           "a platform action, not a data edit"})


def fix_pass(homes, result, do_fix):
    """Twin-drift repairs for FAILING-CODE entries, or STUCK records."""
    for entries in homes.values():
        for entry in entries:
            if entry["class"] != "FAILING-CODE":
                continue
            record = {"item": f"{entry['home']}: {entry['name']}",
                      "failure": entry["problems"]}
            if not do_fix:
                record["attempt"] = "fix pass disabled (--no-fix)"
                result["stuck"].append(record)
                continue
            fixed, note = fix_twin_drift(entry, homes)
            record["attempt"] = note
            if fixed:
                entry["class"] = "HEALTHY"
                entry["notes"].append(f"FIXED by Project Sandbox: {note}")
                result["fixes"].append(record)
            else:
                result["stuck"].append(record)


def sweep_estate(sandbox, kit, timeout=SUITE_TIMEOUT, do_fix=True,
                 do_mutation=True):
    result = {"sandbox": sandbox, "kit": kit, "homes": {}, "fixes": [],
              "stuck": [], "owed": [], "data": [], "mutation": None}
    homes = {}
    for label, home in (("sandbox", sandbox), ("kit", kit)):
        entries, orphans = sweep_home(home, timeout)
        if entries is None:
            return None
        homes[home] = entries
        result["homes"][label] = entries
        for name in orphans:
            result["owed"].append(
                {"item": f"{label}: {name}", "owner": "suite registry",
                 "reason": "test suite with no program of its stem"})
    probe_data(sandbox, do_fix, result)
    fix_pass(homes, result, do_fix)
    if do_mutation:
        result["mutation"] = mutation_verdict(sandbox, kit)
    return result


def totals(result):
    counts = {name: 0 for name in CLASSES}
    for entries in result["homes"].values():
        for entry in entries:
            counts[entry["class"]] += 1
    counts["FAILING-DATA"] += len(result["data"])
    return counts


def render_entry_details(entry):
    lines = []
    for kind, detail in entry["problems"]:
        lines.append(f"  - {kind}: {detail}")
    for note in entry["notes"]:
        lines.append(f"  - {note}")
    return lines


def render_report(result):
    counts = totals(result)
    lines = ["# PROJECT SANDBOX — estate sweep + repair report",
             "",
             f"Run: {time.strftime('%Y-%m-%d %H:%M %Z')}",
             f"Homes: sandbox `{result['sandbox']}` · kit `{result['kit']}`",
             "",
             "## Morning-summary lift",
             "",
             f"Project Sandbox swept the whole estate: "
             f"{counts['HEALTHY']} healthy, {counts['FAILING-CODE']} "
             f"failing-code, {counts['FAILING-DATA']} failing-data, "
             f"{counts['NOT-RUN']} not-run. "
             f"Fixes applied: {len(result['fixes'])}. "
             f"Stuck: {len(result['stuck'])}. Owed: {len(result['owed'])}.",
             ""]
    mutation = result["mutation"]
    if mutation and "verdict" in mutation:
        lines += [f"Known item — the Magnet's suite under the Mutation "
                  f"Pass: {mutation['verdict']}, killed "
                  f"{mutation['killed']}/{mutation['total']} mutants."]
        for survivor in mutation["survivors"]:
            lines.append(f"- {survivor}")
        lines.append("")
    for label in ("sandbox", "kit"):
        entries = result["homes"][label]
        lines += [f"## {label} — {len(entries)} programs", ""]
        for wanted in CLASSES:
            group = [e for e in entries if e["class"] == wanted]
            if not group:
                continue
            lines.append(f"### {wanted} ({len(group)})")
            for entry in group:
                lines.append(f"- **{entry['name']}**")
                lines += render_entry_details(entry)
            lines.append("")
    if result["data"]:
        lines += ["## Failing data (estate registries)", ""]
        for item in result["data"]:
            lines.append(f"- **{item['item']}** — {item['detail']}"
                         + (f" — outcome: {item['outcome']}"
                            if "outcome" in item else ""))
            if "fix_attempt" in item:
                lines.append(f"  - fix attempt: {item['fix_attempt']}")
        lines.append("")
    if result["fixes"]:
        lines += ["## Fixes applied", ""]
        for fix in result["fixes"]:
            lines.append(f"- {fix['item']} — {fix['attempt']}")
            for kind, detail in fix["failure"]:
                lines.append(f"  - was: {kind}: {detail}")
        lines.append("")
    if result["stuck"]:
        lines += ["## Stuck (fix attempted, not healed)", ""]
        for item in result["stuck"]:
            lines.append(f"- {item['item']} — attempt: {item['attempt']}")
            for kind, detail in item["failure"]:
                lines.append(f"  - {kind}: {detail}")
        lines.append("")
    if result["owed"]:
        lines += ["## Owed (owner named)", ""]
        for item in result["owed"]:
            lines.append(f"- {item['item']} — owner: {item['owner']} — "
                         f"{item['reason']}")
        lines.append("")
    return "\n".join(lines) + "\n"


def main(arguments):
    sandbox, kit, report = DEFAULT_SANDBOX, DEFAULT_KIT, DEFAULT_REPORT
    timeout, do_fix, do_mutation = SUITE_TIMEOUT, True, True
    index = 0
    while index < len(arguments):
        flag = arguments[index]
        if flag == "--sandbox":
            sandbox = arguments[index + 1]; index += 2
        elif flag == "--kit":
            kit = arguments[index + 1]; index += 2
        elif flag == "--report":
            report = arguments[index + 1]; index += 2
        elif flag == "--timeout":
            timeout = int(arguments[index + 1]); index += 2
        elif flag == "--no-fix":
            do_fix = False; index += 1
        elif flag == "--no-mutation":
            do_mutation = False; index += 1
        else:
            print(__doc__)
            return 2
    if not os.path.isdir(sandbox) or not os.path.isdir(kit):
        print("NOT-RUN: an estate home is missing "
              f"(sandbox={sandbox}, kit={kit})")
        return 2
    result = sweep_estate(sandbox, kit, timeout, do_fix, do_mutation)
    if result is None:
        print("NOT-RUN: an estate home vanished mid-sweep")
        return 2
    with open(report, "w") as handle:
        handle.write(render_report(result))
    counts = totals(result)
    print(f"PROJECT SANDBOX: {counts['HEALTHY']} healthy, "
          f"{counts['FAILING-CODE']} failing-code, "
          f"{counts['FAILING-DATA']} failing-data, "
          f"{counts['NOT-RUN']} not-run | fixes {len(result['fixes'])}, "
          f"stuck {len(result['stuck'])}, owed {len(result['owed'])}")
    print(f"report: {report}")
    return 1 if (counts["FAILING-CODE"] or result["owed"]) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
