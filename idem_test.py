#!/usr/bin/env python3
"""IDEMPOTENCY TESTS — prove the three paths: a new key records intent,
the same key + same payload replays instead of re-executing, and the
same key + a different payload is a hard error. Scratch state only.
Run: python3 idem_test.py — exit 0 only if every check passes.
"""
import os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import idem

failures = []

def check(label, condition, evidence):
    mark = "ok" if condition else "FAIL"
    print(f"[{mark}] {label} — {evidence}")
    if not condition:
        failures.append(label)

def main():
    with tempfile.TemporaryDirectory() as directory:
        path = os.path.join(directory, "idem.json")
        payload = b"the exact post text"
        changed = b"a different post text entirely"

        word, message = idem.begin(path, "post", "facebook", payload)
        check("new key records intent", word == "NEW", message)
        token = message.split()[1]

        word, message = idem.begin(path, "post", "facebook", payload)
        check("retry while in progress does not re-execute",
              word == "EXISTING" and "in progress" in message, message)

        word, message = idem.complete(path, token, "post-id-123")
        check("complete records the outcome", word == "COMPLETED", message)

        word, message = idem.begin(path, "post", "facebook", payload)
        check("retry after completion replays the recorded result",
              word == "EXISTING" and "post-id-123" in message, message)

        word, message = idem.begin(path, "post", "facebook", changed)
        check("same key, different payload is a hard error",
              word == "ERROR" and "DIFFERENT payload" in message, message)

        word, message = idem.complete(path, "no-such-token", "result")
        check("unknown token is NOT-RUN, never a guess",
              word == "NOT-RUN", message)

        word, message = idem.begin(path, "post", "threads", payload)
        check("a different target is a different operation",
              word == "NEW", message)

    total = 7
    print(f"idem: {total - len(failures)}/{total} checks passed")
    return 1 if failures else 0

if __name__ == "__main__":
    sys.exit(main())
