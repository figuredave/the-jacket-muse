#!/usr/bin/env python3
"""CHAINLOG (Find 14 / C1, David, 2026-12-25) — an append-only log whose
history is provable, not promised. Each entry stores the hash of the
entry before it; `verify` replays the whole chain and names the first
broken link. An edited, reordered, or deleted entry breaks the chain
at a specific sequence number — "the record never trims" becomes a
checkable fact instead of a character claim.
Format for new diary/gate logs going forward: one JSON object per line
{seq, at, prev, entry, hash}. Existing logs are NOT rewritten; this is
the wrapper format for new chained logs only.
Run: chainlog.py append <logfile> <entry text>
     chainlog.py verify <logfile>
"""
import hashlib, json, sys, datetime, os

GENESIS = "0" * 64

def entry_hash(previous, sequence, stamp, entry):
    material = f"{previous}|{sequence}|{stamp}|{entry}"
    return hashlib.sha256(material.encode("utf-8")).hexdigest()

def read_records(logfile):
    records = []
    with open(logfile, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records

def append_entry(logfile, entry):
    records = read_records(logfile) if os.path.exists(logfile) else []
    previous = records[-1]["hash"] if records else GENESIS
    sequence = len(records) + 1
    stamp = datetime.datetime.now().isoformat(timespec="seconds")
    record = {"seq": sequence, "at": stamp, "prev": previous,
              "entry": entry,
              "hash": entry_hash(previous, sequence, stamp, entry)}
    with open(logfile, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(record) + "\n")
    return record

def verify_chain(logfile):
    """Return (ok, message). Names the first broken link, if any."""
    if not os.path.exists(logfile):
        return False, f"NOT-RUN: no chain log at {logfile}"
    try:
        records = read_records(logfile)
    except (json.JSONDecodeError, KeyError) as problem:
        return False, f"BROKEN: unreadable record — {problem}"
    previous = GENESIS
    for position, record in enumerate(records, 1):
        if record.get("seq") != position:
            return False, (f"BROKEN at entry {position}: sequence reads "
                           f"{record.get('seq')} — an entry was removed "
                           "or reordered")
        if record.get("prev") != previous:
            return False, (f"BROKEN at entry {position}: prev link does "
                           "not match the hash of the entry before it")
        digest = entry_hash(record["prev"], record["seq"],
                            record["at"], record["entry"])
        if digest != record.get("hash"):
            return False, (f"BROKEN at entry {position}: hash mismatch — "
                           "this entry's text was altered after writing")
        previous = record["hash"]
    return True, f"CHAIN CLEAN: {len(records)} entries, every link intact"

def main():
    arguments = sys.argv[1:]
    if len(arguments) >= 3 and arguments[0] == "append":
        record = append_entry(arguments[1], " ".join(arguments[2:]))
        print(f"APPENDED seq {record['seq']} hash {record['hash'][:12]}")
        return 0
    if len(arguments) == 2 and arguments[0] == "verify":
        ok, message = verify_chain(arguments[1])
        print(message)
        return 0 if ok else 1
    print(__doc__)
    return 2

if __name__ == "__main__":
    sys.exit(main())
