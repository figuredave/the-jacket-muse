#!/usr/bin/env python3
"""ARMING TESTS — prove the sequence BITES: the happy path fires only
on spend, a standby that restates the wrong target aborts, go without
standby is refused, and a spent token cannot fire twice.
Run: python3 arming_test.py — exit 0 only if every check passes.
"""
import hashlib, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import arming

failures = []

def check(label, condition, evidence):
    mark = "ok" if condition else "FAIL"
    print(f"[{mark}] {label} — {evidence}")
    if not condition:
        failures.append(label)

def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def main():
    with tempfile.TemporaryDirectory() as directory:
        path = os.path.join(directory, "arming.json")
        payload = digest("the real post text")
        other = digest("a different text entirely")

        word, message = arming.warn(path, "post-1", "facebook", payload)
        check("warn records target and payload", word == "WARNED", message)

        word, message = arming.issue_go(path, "post-1")
        check("go without standby is refused",
              word == "ERROR" and "standby" in message, message)

        word, message = arming.standby(path, "post-1", "facebook", payload)
        check("standby restating the warn stands by",
              word == "STANDING", message)

        word, message = arming.issue_go(path, "post-1")
        check("go issues the commit token", word == "GO", message)
        token = message.split()[1]

        word, message = arming.spend(path, token)
        check("spend consumes the token and fires",
              word == "SPENT", message)

        word, message = arming.spend(path, token)
        check("a spent token cannot fire twice",
              word == "ERROR" and "already spent" in message, message)

        arming.warn(path, "post-2", "facebook", payload)
        word, message = arming.standby(path, "post-2", "threads", payload)
        check("standby naming the wrong target aborts",
              word == "ABORTED", message)

        word, message = arming.issue_go(path, "post-2")
        check("an aborted action cannot go",
              word == "ERROR", message)

        arming.warn(path, "post-3", "facebook", payload)
        word, message = arming.standby(path, "post-3", "facebook", other)
        check("standby with the wrong payload aborts",
              word == "ABORTED", message)

        word, message = arming.spend(path, "deadbeef" * 4)
        check("an unknown token is NOT-RUN, never a fire",
              word == "NOT-RUN", message)

    total = 10
    print(f"arming: {total - len(failures)}/{total} checks passed")
    return 1 if failures else 0

if __name__ == "__main__":
    sys.exit(main())
