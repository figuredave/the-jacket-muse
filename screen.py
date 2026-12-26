#!/usr/bin/env python3
"""THE CONTRIBUTION SCREEN (David, 2026-12-25, memory 2026-12-25.md:
"You gotta approve every single key... they don't destroy the master
code" — the owner approves every change; CONTRIBUTING.md rule 1 "The
owner approves every change" and rule 5 "Proof earns the yes... it must
prove it makes a better version: the test suite passes with it, and the
improvement is shown").

Input: a submission packet — a folder of changed files plus its claim.
Three screens, in order:
  MALICE — scan for the house's known bad shapes: credential access,
    exfiltration, deletion of records, license stripping (marker sets
    below, each tied to the contribution law: no malice, owner approves,
    master code is not destroyed).
  PROOF — the packet must CARRY its evidence: test files and a
    before/after demonstration. Claims without artifacts read UNPROVEN.
  MASTER-INTEGRITY — the kit's own harness (run_tests.py, if present)
    runs against a COPY of the kit with the packet applied, in a
    scratch dir. Master suites must stay green. The real kit is never
    touched; this screen never applies anything.
Output: screen-report.json + a printed verdict —
SCREENED-CLEAN / FLAGGED / UNPROVEN, with reasons.

Run: screen.py <packet-folder> [--kit PATH] [--report PATH]
Exit: 0 clean, 1 flagged or unproven, 2 usage / NOT-RUN.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_KIT = os.path.expanduser("~/workspace/your_files/the-jacket")
MALICE = [
    ("credential access", re.compile(
        r"id_rsa|\.env\b|credentials\.|api[_-]?key\s*=|password\s*=|"
        r"open\([^)]*secret", re.I)),
    ("exfiltration", re.compile(
        r"requests\.(post|put)\(\s*['\"]https?://|urllib\.request\."
        r"urlopen\(\s*['\"]https?://|curl\s+.*-d\s|socket\.connect", re.I)),
    ("deletion of records", re.compile(
        r"os\.remove\(|os\.unlink\(|shutil\.rmtree\(|rm\s+-rf", re.I)),
    ("license stripping", re.compile(
        r"remove.*license|delete.*license|strip.*license|"
        r"no longer.*licen[cs]e", re.I)),
]
PROOF_TEST = re.compile(r"test|_test\.py$", re.I)
PROOF_DEMO = re.compile(r"before|after|demo|evidence|proof", re.I)


def packet_files(packet):
    found = []
    for root, dirs, names in os.walk(packet):
        dirs[:] = [name for name in dirs if name != "__pycache__"]
        for name in names:
            found.append(os.path.relpath(os.path.join(root, name), packet))
    return sorted(found)


def malice_scan(packet, files):
    findings = []
    for rel in files:
        path = os.path.join(packet, rel)
        try:
            with open(path, encoding="utf-8", errors="ignore") as handle:
                text = handle.read()
        except OSError:
            continue
        for label, pattern in MALICE:
            if pattern.search(text):
                findings.append(f"{label} marker in {rel}")
    return findings


def proof_scan(files):
    has_tests = any(PROOF_TEST.search(name) for name in files)
    has_demo = any(PROOF_DEMO.search(name) for name in files)
    return has_tests, has_demo


def master_integrity(packet, files, kit):
    harness = os.path.join(kit, "run_tests.py")
    if not os.path.isfile(harness):
        return "NOT-RUN", "kit carries no run_tests.py harness"
    scratch = tempfile.mkdtemp(prefix="screen-kit-")
    try:
        work = os.path.join(scratch, "kit")
        shutil.copytree(kit, work, ignore=shutil.ignore_patterns(
            "__pycache__", "*.zip", "*.png", "*.webp"))
        for rel in files:
            if PROOF_TEST.search(rel) or PROOF_DEMO.search(rel):
                continue
            dest = os.path.join(work, rel)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.copy2(os.path.join(packet, rel), dest)
        proc = subprocess.run([sys.executable,
                               os.path.join(work, "run_tests.py")],
                              capture_output=True, text=True, timeout=300)
        tail = (proc.stdout + proc.stderr).strip().splitlines()
        note = tail[-1] if tail else "harness printed nothing"
        if proc.returncode == 0:
            return "GREEN", note
        return "RED", note
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def main():
    args = [item for item in sys.argv[1:]]
    kit = os.environ.get("SCREEN_KIT", DEFAULT_KIT)
    report_path = os.environ.get(
        "SCREEN_REPORT", os.path.join(HERE, "screen-report.json"))
    positional = []
    index = 0
    while index < len(args):
        if args[index] == "--kit" and index + 1 < len(args):
            kit = args[index + 1]
            index += 2
        elif args[index] == "--report" and index + 1 < len(args):
            report_path = args[index + 1]
            index += 2
        else:
            positional.append(args[index])
            index += 1
    if len(positional) != 1 or not os.path.isdir(positional[0]):
        print(__doc__)
        return 2
    packet = positional[0]
    files = packet_files(packet)
    findings = malice_scan(packet, files)
    has_tests, has_demo = proof_scan(files)
    reasons = list(findings)
    if findings:
        verdict = "FLAGGED"
        integrity, note = "SKIPPED", "malice found — master run skipped"
    else:
        integrity, note = master_integrity(packet, files, kit)
        if integrity == "RED":
            verdict = "FLAGGED"
            reasons.append(f"master suites went RED with the packet "
                           f"applied to a copy: {note}")
        elif not (has_tests and has_demo):
            verdict = "UNPROVEN"
            lacking = []
            if not has_tests:
                lacking.append("test artifacts")
            if not has_demo:
                lacking.append("a before/after demonstration")
            reasons.append("proof screen: packet carries no " +
                           " or ".join(lacking) +
                           " — claimed better is not better (rule 5)")
        elif integrity == "NOT-RUN":
            verdict = "UNPROVEN"
            reasons.append(f"master-integrity {note} — cannot prove "
                           "the master stays green, so not clean")
        else:
            verdict = "SCREENED-CLEAN"
            reasons.append(f"master suites GREEN on a scratch copy: "
                           f"{note}")
    report = {"at": datetime.now().isoformat(timespec="seconds"),
              "packet": os.path.abspath(packet), "files": files,
              "verdict": verdict, "reasons": reasons,
              "master_integrity": integrity}
    with open(report_path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=1)
    print(f"VERDICT {verdict} — report at {report_path}")
    for reason in reasons:
        print(f"  - {reason}")
    return 0 if verdict == "SCREENED-CLEAN" else 1


if __name__ == "__main__":
    sys.exit(main())
