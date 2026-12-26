#!/usr/bin/env python3
"""BALANCE TIERS TESTS — the tiers sidecar grades binding force without
touching the board: show prints LAW beside the two locked faders,
STANDARD beside the ruled faders, PRACTICE beside voice, and every
needle and lock reads exactly as it did before tiers existed.
Runs against a scratch copy of the board; the real board is untouched.
Run: python3 balance_tiers_test.py — exit 0 only if all checks pass.
"""
import os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
failures = []

def check(label, condition, evidence):
    mark = "ok" if condition else "FAIL"
    print(f"[{mark}] {label} — {evidence}")
    if not condition:
        failures.append(label)

def main():
    with tempfile.TemporaryDirectory() as directory:
        for filename in ("balance.py", "balance.json", "tiers.json"):
            shutil.copy(os.path.join(HERE, filename),
                        os.path.join(directory, filename))
        script = os.path.join(directory, "balance.py")
        result = subprocess.run([sys.executable, script, "show"],
                                capture_output=True, text=True)
        output = result.stdout
        check("show runs with the sidecar present",
              result.returncode == 0, f"exit {result.returncode}")
        for name, tier in (("strictness", "LAW"), ("disclosure", "LAW"),
                           ("speed", "STANDARD"), ("autonomy", "STANDARD"),
                           ("crew", "STANDARD"), ("outreach", "STANDARD"),
                           ("voice", "PRACTICE")):
            check(f"{name} carries tier {tier}",
                  f"{name} [{tier}]" in output,
                  next((line for line in output.splitlines()
                        if line.startswith(name)), "line missing"))
        check("locked needles unmoved",
              "strictness [LAW]: flow [100] hard gate LOCKED" in output
              and "disclosure [LAW]: unmarked [100] AI labeled LOCKED"
              in output, "both locked faders still read 100 LOCKED")
        check("ruled needles unmoved",
              "[65]" in output and "[85]" in output
              and "[60]" in output and "[40]" in output
              and "[15]" in output,
              "speed 65, autonomy 85, crew 60, outreach 40, voice 15")

    total = 10
    print(f"balance tiers: {total - len(failures)}/{total} checks passed")
    return 1 if failures else 0

if __name__ == "__main__":
    sys.exit(main())
