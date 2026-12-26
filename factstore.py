#!/usr/bin/env python3
"""FACTSTORE — The Memory Keeper (Words Hunt item 9, David's ruling
2026-12-26) — a bi-temporal fact store with a write gate.

Every fact carries TWO clocks: valid time (valid_from / valid_to — when
the fact is true in the world) and transaction time (created / expired —
when the store learned it, and when that learning was replaced). Every
fact also carries provenance: no source citation, no write.

Writes pass the gate as one of four operations:
  ADD       a brand-new fact gets a brand-new fact_id.
  UPDATE    a correction to a live fact, same fact_id, new revision;
            the old revision expires in transaction time, the valid
            window is untouched.
  SUPERSEDE a new fact replaces a live one: the old fact's valid_to is
            closed at the new fact's valid_from by APPENDING a closure
            record. The original line is never edited.
  NOOP      a decided no-change is itself a record, never silence.

There is NO delete verb. History is invalidated, never erased. The
registry (facts.jsonl, beside this file or $FACTSTORE_FILE) is
append-only and hash-chained in house style: each record stores the
hash of the record before it, so an edited or removed line breaks the
chain and `verify` names the break.

Run: factstore.py write "<statement>" --op ADD|UPDATE|SUPERSEDE|NOOP
         --source "<citation>" [--supersedes <id>] [--valid-from DATE]
     factstore.py get <id> | current "<keyword>" | history <id>
     factstore.py verify
"""
import hashlib, json, os, sys, datetime

GENESIS = "0" * 64
OPERATIONS = ("ADD", "UPDATE", "SUPERSEDE", "NOOP")
DELETE_REFUSAL = ("REFUSED: factstore has no delete verb. Facts are "
                  "invalidated, never erased. To retire a fact, write "
                  "its replacement with --op SUPERSEDE --supersedes "
                  "<id>; the old fact's valid window closes and its "
                  "line stays in the chain forever.")


def store_path():
    override = os.environ.get("FACTSTORE_FILE")
    if override:
        return override
    return os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "facts.jsonl")


def record_hash(record):
    body = {key: value for key, value in record.items() if key != "hash"}
    material = json.dumps(body, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def read_records(path):
    records = []
    if not os.path.exists(path):
        return records
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def append_record(path, fields):
    records = read_records(path)
    record = dict(fields)
    record["seq"] = len(records) + 1
    record["prev"] = records[-1]["hash"] if records else GENESIS
    record["hash"] = record_hash(record)
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record


def replay(records):
    """Fold the append-only lines into live state. Nothing is edited:
    closures and later revisions change the READING, not the lines."""
    facts = {}
    noops = []
    for record in records:
        kind = record["kind"]
        if kind == "fact":
            fact = facts.setdefault(record["fact_id"], {
                "fact_id": record["fact_id"], "revisions": [],
                "valid_from": record["valid_from"], "valid_to": None,
                "supersedes": record["supersedes"],
                "superseded_by": None})
            fact["revisions"].append(record)
        elif kind == "closure":
            target = facts.get(record["fact_id"])
            if target is not None:
                target["valid_to"] = record["valid_to"]
                target["superseded_by"] = record["superseded_by"]
        elif kind == "noop":
            noops.append(record)
    for fact in facts.values():
        revisions = fact["revisions"]
        for index, revision in enumerate(revisions):
            following = (revisions[index + 1] if index + 1 < len(revisions)
                         else None)
            revision["expired"] = (following["created"] if following
                                   else None)
        fact["current"] = revisions[-1]
    return facts, noops


def is_live(fact, facts):
    return fact is not None and fact["superseded_by"] is None


def next_fact_id(facts):
    highest = 0
    for fact_id in facts:
        highest = max(highest, int(fact_id[1:]))
    return f"F{highest + 1:04d}"


def parse_date(text, label):
    try:
        return datetime.date.fromisoformat(text).isoformat()
    except (ValueError, TypeError):
        raise SystemExit(f"REFUSED: {label} must be YYYY-MM-DD, "
                         f"got {text!r}")


def now_stamp():
    return datetime.datetime.now().isoformat(timespec="seconds")


def gate_write(path, statement, operation, source, target_id, valid_from):
    """The write gate. Returns (message, exit_code); writes only when
    every rule for the operation passes."""
    if operation == "DELETE":
        return DELETE_REFUSAL, 2
    if operation not in OPERATIONS:
        return (f"REFUSED: --op must be one of "
                f"{'/'.join(OPERATIONS)}; got {operation!r}."), 2
    if not source or not source.strip():
        return ("REFUSED: no provenance, no write. Every fact needs a "
                "--source citation naming where it came from."), 2
    if not statement or not statement.strip():
        return "REFUSED: an empty statement is not a fact.", 2
    facts, _noops = replay(read_records(path))
    today = datetime.date.today().isoformat()
    start = parse_date(valid_from, "--valid-from") if valid_from else today
    stamp = now_stamp()
    if operation == "NOOP":
        record = append_record(path, {
            "kind": "noop", "op": "NOOP", "fact_id": target_id,
            "statement": statement, "valid_from": None, "valid_to": None,
            "created": stamp, "expired": None, "provenance": source,
            "supersedes": None})
        return (f"NOOP RECORDED seq {record['seq']}: {statement}"), 0
    if operation == "ADD":
        if target_id:
            return ("REFUSED: ADD takes no --supersedes. To replace a "
                    "live fact, use --op SUPERSEDE."), 2
        fact_id = next_fact_id(facts)
        append_record(path, {
            "kind": "fact", "op": "ADD", "fact_id": fact_id,
            "statement": statement, "valid_from": start, "valid_to": None,
            "created": stamp, "expired": None, "provenance": source,
            "supersedes": None})
        return f"ADDED {fact_id} (valid from {start}): {statement}", 0
    target = facts.get(target_id) if target_id else None
    if not is_live(target, facts):
        return (f"REFUSED: {operation} requires --supersedes naming a "
                f"live fact; {target_id!r} is not one."), 2
    if operation == "UPDATE":
        append_record(path, {
            "kind": "fact", "op": "UPDATE", "fact_id": target_id,
            "statement": statement,
            "valid_from": target["valid_from"], "valid_to": None,
            "created": stamp, "expired": None, "provenance": source,
            "supersedes": None})
        return (f"UPDATED {target_id}: new revision recorded, prior "
                f"revision expired at {stamp}"), 0
    fact_id = next_fact_id(facts)
    append_record(path, {
        "kind": "fact", "op": "SUPERSEDE", "fact_id": fact_id,
        "statement": statement, "valid_from": start, "valid_to": None,
        "created": stamp, "expired": None, "provenance": source,
        "supersedes": target_id})
    append_record(path, {
        "kind": "closure", "op": "SUPERSEDE", "fact_id": target_id,
        "statement": f"closed by {fact_id}", "valid_from": None,
        "valid_to": start, "created": stamp, "expired": None,
        "provenance": source, "supersedes": None,
        "superseded_by": fact_id})
    return (f"SUPERSEDED {target_id} -> {fact_id}: {target_id} valid "
            f"until {start}; its original line is untouched"), 0


def describe_fact(fact):
    current = fact["current"]
    lines = [f"{fact['fact_id']}: {current['statement']}",
             f"  valid: {fact['valid_from']} .. "
             f"{fact['valid_to'] or 'open (still valid)'}",
             f"  recorded: {current['created']}  provenance: "
             f"{current['provenance']}"]
    if fact["supersedes"]:
        lines.append(f"  supersedes: {fact['supersedes']}")
    if fact["superseded_by"]:
        lines.append(f"  superseded by: {fact['superseded_by']}")
    if len(fact["revisions"]) > 1:
        lines.append(f"  revisions: {len(fact['revisions'])} "
                     "(UPDATE history in the chain)")
    return lines


def command_get(path, fact_id):
    facts, _noops = replay(read_records(path))
    fact = facts.get(fact_id)
    if fact is None:
        print(f"NOT FOUND: no fact {fact_id} in the store")
        return 1
    print("\n".join(describe_fact(fact)))
    return 0


def command_current(path, keyword):
    facts, _noops = replay(read_records(path))
    today = datetime.date.today().isoformat()
    needle = keyword.lower()
    shown = 0
    for fact in facts.values():
        window_open = fact["valid_from"] <= today
        window_unclosed = (fact["valid_to"] is None
                           or today < fact["valid_to"])
        matches = needle in fact["current"]["statement"].lower()
        if window_open and window_unclosed and matches:
            print("\n".join(describe_fact(fact)))
            shown += 1
    if not shown:
        print(f"NO CURRENT FACTS match {keyword!r} as of {today}")
    return 0


def command_history(path, fact_id):
    facts, _noops = replay(read_records(path))
    if fact_id not in facts:
        print(f"NOT FOUND: no fact {fact_id} in the store")
        return 1
    root = fact_id
    while facts[root]["supersedes"]:
        root = facts[root]["supersedes"]
    chain = []
    cursor = root
    while cursor is not None:
        chain.append(cursor)
        cursor = facts[cursor]["superseded_by"]
    for step, member in enumerate(chain, 1):
        marker = " <-- you asked here" if member == fact_id else ""
        fact = facts[member]
        print(f"{step}. {member} [{fact['valid_from']} .. "
              f"{fact['valid_to'] or 'open'}] "
              f"{fact['current']['statement']}{marker}")
    return 0


def command_verify(path):
    records = read_records(path)
    previous = GENESIS
    for position, record in enumerate(records, 1):
        if record.get("seq") != position or record.get("prev") != previous:
            print(f"BROKEN at record {position}: chain link mismatch — "
                  "a line was removed, reordered, or edited")
            return 1
        if record_hash(record) != record.get("hash"):
            print(f"BROKEN at record {position}: hash mismatch — this "
                  "record was altered after writing")
            return 1
        previous = record["hash"]
    print(f"CHAIN CLEAN: {len(records)} records, every link intact")
    return 0


def parse_write_args(arguments):
    options = {"statement": None, "op": None, "source": None,
               "supersedes": None, "valid_from": None}
    flags = {"--op": "op", "--source": "source",
             "--supersedes": "supersedes", "--valid-from": "valid_from"}
    position = 0
    while position < len(arguments):
        token = arguments[position]
        if token in flags and position + 1 < len(arguments):
            options[flags[token]] = arguments[position + 1]
            position += 2
        elif token.startswith("--"):
            raise SystemExit(f"REFUSED: unknown or valueless flag {token}")
        elif options["statement"] is None:
            options["statement"] = token
            position += 1
        else:
            raise SystemExit("REFUSED: write takes ONE statement; "
                             "quote it as a single argument")
    return options


def main():
    arguments = sys.argv[1:]
    path = store_path()
    if not arguments:
        print(__doc__)
        return 2
    command = arguments[0]
    if command == "delete":
        print(DELETE_REFUSAL)
        return 2
    if command == "write" and len(arguments) >= 2:
        options = parse_write_args(arguments[1:])
        message, code = gate_write(path, options["statement"],
                                   (options["op"] or "").upper(),
                                   options["source"],
                                   options["supersedes"],
                                   options["valid_from"])
        print(message)
        return code
    if command == "get" and len(arguments) == 2:
        return command_get(path, arguments[1])
    if command == "current" and len(arguments) == 2:
        return command_current(path, arguments[1])
    if command == "history" and len(arguments) == 2:
        return command_history(path, arguments[1])
    if command == "verify" and len(arguments) == 1:
        return command_verify(path)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
