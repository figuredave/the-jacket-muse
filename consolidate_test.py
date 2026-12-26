#!/usr/bin/env python3
"""CONSOLIDATE TESTS — prove the proposer BITES: a known fixture day
produces exactly the known proposal set (one above threshold staged,
one below threshold counted and NOT proposed), a supersedes line
makes a SUPERSEDE, a re-run stages nothing twice, and a proposal run
leaves MEMORY.md byte-identical — the proposer has no write path to
memory, proven on bytes, not promised.
Run: python3 consolidate_test.py — exit 0 only if every check passes.
"""
import hashlib, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import consolidate

failures = []
attempted = []

def check(label, condition, evidence):
    attempted.append(label)
    mark = "ok" if condition else "FAIL"
    print(f"[{mark}] {label} — {evidence}")
    if not condition:
        failures.append(label)

DAY_FIXTURE = """# Fixture day

- [correction|high] The standing rule now reads: people can use it free.
  - claim: fixtureclaim00000000000000000001
  - supersedes: the older contributors-only wording
  - sources: message:fixture
- [fact|low] A minor note about the weather being mild today.
  - claim: fixtureclaim00000000000000000002
"""

MEMORY_FIXTURE = "# MEMORY.md fixture\n\n- an existing line that must not move\n"


def digest_bytes(payload):
    return hashlib.sha256(payload).hexdigest()


def main():
    with tempfile.TemporaryDirectory() as directory:
        day_path = os.path.join(directory, "2026-12-26.md")
        staging_path = os.path.join(directory, "proposals.jsonl")
        memory_path = os.path.join(directory, "MEMORY.md")
        with open(day_path, "w", encoding="utf-8") as handle:
            handle.write(DAY_FIXTURE)
        with open(memory_path, "w", encoding="utf-8") as handle:
            handle.write(MEMORY_FIXTURE)
        with open(memory_path, "rb") as handle:
            before = digest_bytes(handle.read())

        summary = consolidate.propose(day_path, staging_path)
        check("two observations read", summary["observed"] == 2,
              f"observed={summary['observed']}")
        check("summed importance reported (5 + 1)",
              summary["summed_importance"] == 6,
              f"sum={summary['summed_importance']}")
        check("exactly one proposal staged",
              summary["proposed"] == 1, f"proposed={summary['proposed']}")
        check("below-threshold observation counted, not proposed",
              summary["below_threshold"] == 1,
              f"below={summary['below_threshold']}")

        proposal = summary["proposals"][0]
        check("the correction scores importance 5",
              proposal["importance"] == 5,
              f"importance={proposal['importance']} ({proposal['reason']})")
        check("supersedes line makes kind SUPERSEDE",
              proposal["kind"] == "SUPERSEDE", proposal["kind"])
        check("evidence cites the day file line",
              proposal["evidence"] == "2026-12-26.md:L3",
              proposal["evidence"])
        check("proposal starts PENDING",
              proposal["status"] == "PENDING", proposal["status"])

        with open(memory_path, "rb") as handle:
            after = digest_bytes(handle.read())
        check("MEMORY.md byte-identical after the run", before == after,
              f"sha256 {before[:12]} == {after[:12]}")

        again = consolidate.propose(day_path, staging_path)
        check("re-run stages nothing twice",
              again["proposed"] == 0 and again["already_staged"] == 1,
              f"proposed={again['proposed']} "
              f"already={again['already_staged']}")

    print(f"consolidate_test: {len(attempted) - len(failures)}/"
          f"{len(attempted)} checks passed"
          if not failures else
          f"consolidate_test: FAILURES {failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
