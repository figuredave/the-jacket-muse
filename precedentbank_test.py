#!/usr/bin/env python3
"""Tests for precedentbank.py — the refusal cases are the point:
unpaired precedent refused, ruling without ratio/scope refused,
out-of-scope apply refused without a distinguishing step, and the
patrol attestation recording NO-PRECEDENT-FOUND."""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.join(HERE, "precedentbank.py")
RESULTS = []


def case(name, ok, detail=""):
    RESULTS.append((name, ok))
    print(("PASS " if ok else "FAIL ") + name +
          ((" — " + detail) if detail and not ok else ""))


def run(env, *args):
    return subprocess.run([sys.executable, TARGET] + list(args),
                          capture_output=True, text=True, env=env)


def main():
    scratch = tempfile.mkdtemp(prefix="pb-test-")
    env = dict(os.environ)
    env["PB_STORE"] = os.path.join(scratch, "bank.json")
    env["PB_PATROL"] = os.path.join(scratch, "patrol.jsonl")
    proc = run(env, "bank", "--case", "lone case", "--principle", "p",
               "--conditions", "c", "--failure", "f")
    case("unpaired precedent refused",
         proc.returncode == 1 and "REFUSED" in proc.stdout)
    proc = run(env, "bank", "--case", "case A", "--contrast", "case B",
               "--principle", "verify first", "--conditions", "always",
               "--failure", "confident wrong answer")
    case("paired precedent banked", proc.returncode == 0 and
         "BANKED" in proc.stdout, proc.stdout)
    proc = run(env, "ruling", "--ruling", "no AI on Reddit",
               "--scope", "reddit")
    case("ruling without ratio refused",
         proc.returncode == 1 and "REFUSED" in proc.stdout)
    proc = run(env, "ruling", "--ruling", "no AI on Reddit",
               "--ratio", "AI passed as real once, trust cost",
               "--case", "Zhredd", "--scope", "reddit")
    ruling_id = ""
    if "RULED " in proc.stdout:
        ruling_id = proc.stdout.split("RULED ")[1].split(":")[0]
    case("ruling with ratio+scope recorded",
         proc.returncode == 0 and ruling_id.startswith("rule-"),
         proc.stdout)
    proc = run(env, "apply", "--ruling", ruling_id, "--scope", "facebook")
    case("out-of-scope apply refused",
         proc.returncode == 1 and "distinguishing" in proc.stdout)
    proc = run(env, "apply", "--ruling", ruling_id, "--scope", "facebook",
               "--distinguish", "facebook is the owner's own page")
    case("distinguished out-of-scope apply allowed",
         proc.returncode == 0 and "DISTINGUISHED" in proc.stdout)
    proc = run(env, "apply", "--ruling", ruling_id, "--scope", "reddit")
    case("in-scope apply allowed", proc.returncode == 0)
    proc = run(env, "attest", "should the owner verify before posting")
    hits_ok = proc.returncode == 0 and "ATTESTATION" in proc.stdout
    case("attest returns a recorded attestation", hits_ok, proc.stdout)
    proc = run(env, "attest", "zqxjkvbnm wobble")
    patrol = open(env["PB_PATROL"], encoding="utf-8").read()
    last = json.loads(patrol.strip().splitlines()[-1])
    case("no-hit attest reads NO-PRECEDENT-FOUND",
         "NO-PRECEDENT-FOUND" in proc.stdout and
         last["verdict"] == "NO-PRECEDENT-FOUND")
    failed = [name for name, ok in RESULTS if not ok]
    print(f"precedentbank_test: {len(RESULTS) - len(failed)}/"
          f"{len(RESULTS)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
