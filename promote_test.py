#!/usr/bin/env python3
"""Tests for promote.py - the Pattern Promotion Gate + Null-First Gate.

Hand-computed fixtures (p_hat = (1+S)/(2+S+C), patterns.md:2):
  low pass    : S=3, C=0 -> p = 4/5 = 0.800, 3 episodes, C=0 -> PROMOTED
  low blocked : S=3, C=1 -> p = 4/6 = 0.667, C>0 -> NOT-YET
  low thin    : S=2, C=0 -> p = 3/4 = 0.750, only 2 episodes -> NOT-YET
  medium pass : S=8, C=0 -> p = 9/10 = 0.900, S>=5 -> PROMOTED
  medium fail : S=5, C=1 -> p = 6/8 = 0.750 -> NOT-YET
  decay       : one observed episode, weight 10, dated 14 days before
                today -> 2 weeks x 0.95^2 = 0.9025 -> S = 9.025
  no decay    : a correction never decays, however old its date is.
Run: python3 promote_test.py
"""
import datetime
import importlib.util
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = importlib.util.spec_from_file_location(
    "promote", os.path.join(HERE, "promote.py"))
PROMOTE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PROMOTE)
TODAY = datetime.date(2026, 12, 26)
FUTURE = "2027-06-01"


def episode(kind, weight, date_text="2026-12-26"):
    return {"kind": kind, "weight": weight, "date": date_text}


def admitted(expires=FUTURE):
    return {"null_explanation": "chance or habit explains it",
            "base_rate": "base rate recorded",
            "hold_out": "held-out episodes recorded",
            "admitted_on": "2026-12-26", "expires_on": expires}


def pattern(stakes, episodes, admission=None, explicit=False):
    built = {"id": "T1", "name": "fixture", "stakes": stakes,
             "explicit_rule": explicit, "episodes": episodes}
    if admission is not None:
        built["admission"] = admission
    return built


def observed_set(count):
    return [episode("observed", 1) for _ in range(count)]


def check(label, got, want):
    assert got == want, (label, got, want)
    return 1


def check_close(label, got, want):
    assert abs(got - want) < 0.0005, (label, got, want)
    return 1


def run_scan(target):
    prog = os.path.join(HERE, "promote.py")
    done = subprocess.run([sys.executable, prog, "scan", target],
                          capture_output=True, text=True)
    return done.returncode


def main():
    passed = 0
    low_pass = pattern("low", observed_set(3), admitted())
    support, contra, count, p_hat = PROMOTE.score_pattern(low_pass, TODAY)
    passed += check_close("low p_hat", p_hat, 0.800)
    passed += check("low verdict", PROMOTE.verdict(low_pass, TODAY),
                    "PROMOTED")
    low_blocked = pattern("low", observed_set(3) +
                          [episode("contradiction", 1)], admitted())
    support, contra, count, p_hat = PROMOTE.score_pattern(low_blocked, TODAY)
    passed += check_close("blocked p_hat", p_hat, 0.667)
    passed += check("blocked verdict", PROMOTE.verdict(low_blocked, TODAY),
                    "NOT-YET")
    low_thin = pattern("low", observed_set(2), admitted())
    passed += check("thin verdict", PROMOTE.verdict(low_thin, TODAY),
                    "NOT-YET")
    medium_pass = pattern("medium", observed_set(8), admitted())
    support, contra, count, p_hat = PROMOTE.score_pattern(medium_pass, TODAY)
    passed += check_close("medium p_hat", p_hat, 0.900)
    passed += check("medium verdict", PROMOTE.verdict(medium_pass, TODAY),
                    "PROMOTED")
    medium_fail = pattern("medium", observed_set(5) +
                          [episode("contradiction", 1)], admitted())
    passed += check("medium fail", PROMOTE.verdict(medium_fail, TODAY),
                    "NOT-YET")
    high_rich = pattern("high", observed_set(20), admitted())
    passed += check("high verdict", PROMOTE.verdict(high_rich, TODAY),
                    "NEVER-ON-PATTERN-ALONE")
    explicit = pattern("low", [], admitted(), explicit=True)
    passed += check("explicit verdict", PROMOTE.verdict(explicit, TODAY),
                    "PROMOTED")
    decayed = pattern("low", [episode("observed", 10, "2026-12-12")],
                      admitted())
    support, contra, count, p_hat = PROMOTE.score_pattern(decayed, TODAY)
    passed += check_close("decay support", support, 9.025)
    old_fix = pattern("low", [episode("correction", 2, "2025-12-26")],
                      admitted())
    support, contra, count, p_hat = PROMOTE.score_pattern(old_fix, TODAY)
    passed += check_close("correction no decay", support, 2.0)
    silent = pattern("low", [episode("silent", 0.5)], admitted())
    support, contra, count, p_hat = PROMOTE.score_pattern(silent, TODAY)
    passed += check_close("silent p_hat", p_hat, 1.5 / 2.5)
    unadmitted = pattern("low", observed_set(3))
    passed += check("no admission", PROMOTE.verdict(unadmitted, TODAY),
                    "NOT-ADMITTED")
    expired = pattern("low", observed_set(3), admitted("2026-12-25"))
    passed += check("expired verdict", PROMOTE.verdict(expired, TODAY),
                    "EXPIRED")
    live = pattern("low", observed_set(3), admitted("2026-12-27"))
    passed += check("live admission flips", PROMOTE.verdict(live, TODAY),
                    "PROMOTED")
    partial = pattern("low", observed_set(3),
                      {"null_explanation": "only one field",
                       "admitted_on": "2026-12-26", "expires_on": FUTURE})
    passed += check("partial admission", PROMOTE.verdict(partial, TODAY),
                    "NOT-ADMITTED")
    with tempfile.TemporaryDirectory() as folder:
        bad = os.path.join(folder, "bad.txt")
        with open(bad, "w") as handle:
            handle.write("a line claiming it stands on pattern alone\n")
        good = os.path.join(folder, "good.txt")
        with open(good, "w") as handle:
            handle.write("an ordinary line with nothing ruled out\n")
        passed += check("scan bad", run_scan(bad), 1)
        passed += check("scan good", run_scan(good), 0)
        missing = os.path.join(folder, "gone.txt")
        passed += check("scan missing", run_scan(missing), 2)
    print("PROMOTE-TESTS: %d/%d passed" % (passed, passed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
