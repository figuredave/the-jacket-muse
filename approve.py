#!/usr/bin/env python3
"""APPROVE — THE APPROVER (Words Hunt item 10, David, 2026-12-26).

Nightly sleep-time consolidation, approver half. This is a DIFFERENT
program from consolidate.py on purpose (verifier independence): the
proposer never approves, and the approver never proposes.

BOUNDARY, PLAINLY: tonight the approver GATES, it does not apply.
`accept` marks a proposal APPROVED-FOR-APPLY in the append-only,
hash-chained decisions log and prints the exact edit for the
applying hand — Muse in session, who performs the edit as a
reviewed act and can be checked against the printed text. No code
path in this program opens a memory file for writing. `reject`
requires a reason (--why); a rejection without one is refused, so
the log never carries a bare no.

Decisions log: consolidation-decisions.jsonl, one JSON object per
line {seq, at, id, decision, why, prev, hash} — each entry stores
the hash of the entry before it (the chainlog format), so an edited
or deleted decision breaks the chain at a named sequence number.
`verify` replays the chain.

Run: python3 approve.py list
     python3 approve.py accept <proposal-id>
     python3 approve.py reject <proposal-id> --why "reason"
     python3 approve.py verify
"""
import hashlib, json, os, sys, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_PROPOSALS = os.path.join(HERE, "consolidation-proposals.jsonl")
DEFAULT_DECISIONS = os.path.join(HERE, "consolidation-decisions.jsonl")
GENESIS = "0" * 64


def read_jsonl(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def decided_ids(decisions_path):
    decided = {}
    for record in read_jsonl(decisions_path):
        decided[record["id"]] = record
    return decided


def list_pending(proposals_path, decisions_path):
    decided = decided_ids(decisions_path)
    return [proposal for proposal in read_jsonl(proposals_path)
            if proposal["id"] not in decided]


def decision_hash(previous, sequence, stamp, ident, decision, why):
    material = f"{previous}|{sequence}|{stamp}|{ident}|{decision}|{why}"
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def record_decision(decisions_path, ident, decision, why):
    records = read_jsonl(decisions_path)
    previous = records[-1]["hash"] if records else GENESIS
    sequence = len(records) + 1
    stamp = datetime.datetime.now().isoformat(timespec="seconds")
    record = {"seq": sequence, "at": stamp, "id": ident,
              "decision": decision, "why": why, "prev": previous,
              "hash": decision_hash(previous, sequence, stamp, ident,
                                     decision, why)}
    with open(decisions_path, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(record) + "\n")
    return record


def decide(proposals_path, decisions_path, ident, decision, why):
    """Record one decision. Returns (word, message). Refuses unknown
    or already-decided ids, and any rejection without a reason."""
    if decision == "REJECTED" and not (why and why.strip()):
        return "REFUSED", "rejection requires a reason: pass --why"
    proposals = {item["id"]: item for item in read_jsonl(proposals_path)}
    if ident not in proposals:
        return "ERROR", f"no proposal with id {ident}"
    if ident in decided_ids(decisions_path):
        return "ERROR", f"{ident} already decided — the log is append-only"
    record = record_decision(decisions_path, ident, decision,
                             (why or "").strip())
    proposal = proposals[ident]
    if decision == "ACCEPTED":
        message = (f"APPROVED-FOR-APPLY (decision #{record['seq']}): "
                   f"the applying hand makes exactly this edit —\n"
                   f"  kind:   {proposal['kind']}\n"
                   f"  target: {proposal['target']}\n"
                   f"  text:   {proposal['text']}\n"
                   f"  evidence: {proposal['evidence']}")
        return "ACCEPTED", message
    return "REJECTED", (f"rejected (decision #{record['seq']}): "
                        f"{why.strip()}")


def verify_chain(decisions_path):
    if not os.path.exists(decisions_path):
        return False, f"NOT-RUN: no decisions log at {decisions_path}"
    records = read_jsonl(decisions_path)
    previous = GENESIS
    for position, record in enumerate(records, 1):
        if record.get("seq") != position:
            return False, f"BROKEN at entry {position}: sequence gap"
        if record.get("prev") != previous:
            return False, f"BROKEN at entry {position}: prev link mismatch"
        digest = decision_hash(record["prev"], record["seq"], record["at"],
                               record["id"], record["decision"],
                               record["why"])
        if digest != record.get("hash"):
            return False, f"BROKEN at entry {position}: hash mismatch"
        previous = record["hash"]
    return True, f"chain intact: {len(records)} decision(s) replay clean"


def main(argv):
    proposals_path = DEFAULT_PROPOSALS
    decisions_path = DEFAULT_DECISIONS
    args = list(argv)
    while args[:1] in (["--proposals"], ["--decisions"]):
        flag = args.pop(0)
        if flag == "--proposals":
            proposals_path = args.pop(0)
        else:
            decisions_path = args.pop(0)
    if not args:
        print("usage: approve.py list | accept <id> | "
              "reject <id> --why \"reason\" | verify")
        return 2
    command = args.pop(0)
    if command == "list":
        pending = list_pending(proposals_path, decisions_path)
        if not pending:
            print("no pending proposals")
        for proposal in pending:
            print(f"{proposal['id']} [{proposal['kind']}] "
                  f"importance {proposal['importance']} -> "
                  f"{proposal['target']}: {proposal['text'][:90]}")
        return 0
    if command == "verify":
        sound, message = verify_chain(decisions_path)
        print(("OK " if sound else "") + message)
        return 0 if sound else 1
    if command in ("accept", "reject"):
        if not args:
            print(f"ERROR: {command} needs a proposal id")
            return 2
        ident = args.pop(0)
        why = ""
        if args[:1] == ["--why"]:
            args.pop(0)
            why = args.pop(0) if args else ""
        decision = "ACCEPTED" if command == "accept" else "REJECTED"
        word, message = decide(proposals_path, decisions_path, ident,
                               decision, why)
        print(f"{word}: {message}")
        return 0 if word in ("ACCEPTED", "REJECTED") else 1
    print(f"ERROR: unknown command {command}")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
