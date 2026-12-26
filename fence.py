#!/usr/bin/env python3
"""SUCCESSION FENCING + BOUNDED ROLLBACK (patterns.md SUCCESSION
HARDENING, agent-fields annex 2026-12-25: quiesce -> checkpoint ->
replacement validates against LIVE systems -> single writer at a time
-> bounded rollback; "the fencing + rollback pieces are the recorded
additions" to David's handover protocol).

Fencing: fence.json holds the generation token registry. Only the
CURRENT generation's token validates for writes to standing records
(`check <token>`). `succeed <new-gen>` rotates the token; the old token
reads FENCED-OUT forever after, and the rotation is recorded.

Bounded rollback: patterns.md:159 states "bounded rollback" with NO
numeric bound, so the bound set here is ONE recorded step, stated
plainly: `rollback --to <chapter>` is allowed only when the target is
a recorded chapter close in chapters.jsonl (chapter.py's record, with
its FROZEN sha256 manifest) AND it is the most recent recorded chapter
(distance <= 1 step back from the latest). Anything further, or any
unrecorded target, is REFUSED. A rollback writes only a rollback
record into fence.json — it never rewrites the chapters book.

Run: fence.py init
     fence.py check <token>
     fence.py succeed <new-generation-number>
     fence.py rollback --to "<chapter name>"
     fence.py status
Exit: 0 valid / done, 1 refused / fenced-out, 2 usage.
"""
import json
import os
import sys
import uuid
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
FENCE = os.environ.get("FENCE_FILE", os.path.join(HERE, "fence.json"))
BOOK = os.environ.get("FENCE_CHAPTERS", os.path.join(HERE, "chapters.jsonl"))
ROLLBACK_BOUND_STEPS = 1


def load_fence():
    if os.path.isfile(FENCE):
        with open(FENCE, encoding="utf-8") as handle:
            return json.load(handle)
    return None


def save_fence(data):
    with open(FENCE, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=1)


def stamp_now():
    return datetime.now().isoformat(timespec="seconds")




def cmd_init(args):
    if load_fence() is not None:
        print("REFUSED: fence.json already stands — init does not "
              "reset a live registry (that would unfence the old token).")
        return 1
    token = "gen1-" + uuid.uuid4().hex[:12]
    data = {"generation": 1, "token": token, "retired": [],
            "history": [{"at": stamp_now(), "event": "init gen 1"}],
            "rollbacks": []}
    save_fence(data)
    print(f"FENCE RAISED: generation 1, token {token}")
    return 0


def cmd_check(args, data):
    if not args:
        print("usage: fence.py check <token>")
        return 2
    offered = args[0]
    if offered == data["token"]:
        print(f"VALID: token belongs to the current generation "
              f"{data['generation']} — writes allowed")
        return 0
    if offered in data["retired"]:
        print("FENCED-OUT: that token belonged to a retired generation "
              "and never validates again")
        return 1
    print("FENCED-OUT: unknown token — not the current generation's")
    return 1


def cmd_succeed(args, data):
    if not args:
        print("usage: fence.py succeed <new-generation-number>")
        return 2
    try:
        new_gen = int(args[0])
    except ValueError:
        print("REFUSED: generation must be a number")
        return 1
    if new_gen != data["generation"] + 1:
        print(f"REFUSED: generations step by one — current is "
              f"{data['generation']}, so the successor is "
              f"{data['generation'] + 1}, not {new_gen}")
        return 1
    old_token = data["token"]
    data["retired"].append(old_token)
    data["generation"] = new_gen
    data["token"] = f"gen{new_gen}-" + uuid.uuid4().hex[:12]
    data["history"].append({"at": stamp_now(),
                            "event": f"succeed -> gen {new_gen}",
                            "retired_token": old_token})
    save_fence(data)
    print(f"SUCCESSION RECORDED: generation {new_gen}, new token "
          f"{data['token']}; the old token is FENCED-OUT forever")
    return 0


def chapter_records():
    records = []
    if not os.path.isfile(BOOK):
        return records
    with open(BOOK, encoding="utf-8") as handle:
        raw_lines = handle.readlines()
    for line in raw_lines:
        line = line.strip()
        if not line:
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(item, dict) and "entry" in item:
            entry = item["entry"]
            item = json.loads(entry) if isinstance(entry, str) else entry
        if isinstance(item, dict) and item.get("chapter"):
            records.append(item)
    return records


def cmd_rollback(args, data):
    target = None
    if "--to" in args:
        spot = args.index("--to")
        if spot + 1 < len(args):
            target = args[spot + 1]
    if not target:
        print("usage: fence.py rollback --to \"<chapter name>\"")
        return 2
    records = chapter_records()
    names = [entry["chapter"] for entry in records]
    if target not in names:
        print(f"REFUSED: '{target}' is not a recorded chapter/freeze "
              "manifest in chapters.jsonl — rollback goes only to a "
              "recorded checkpoint, never to a remembered one.")
        return 1
    distance = len(names) - 1 - names.index(target)
    if distance > ROLLBACK_BOUND_STEPS:
        print(f"REFUSED: '{target}' is {distance} recorded steps back; "
              f"the bound is {ROLLBACK_BOUND_STEPS} recorded step "
              "(patterns.md:159 states 'bounded' with no number — "
              "one step is the bound set and recorded here).")
        return 1
    chosen = records[names.index(target)]
    if not chosen.get("frozen"):
        print(f"REFUSED: chapter '{target}' carries no FROZEN manifest "
              "— a checkpoint without its hash manifest is no checkpoint.")
        return 1
    data["rollbacks"].append({"at": stamp_now(), "to": target,
                              "distance_steps": distance,
                              "frozen_files": len(chosen["frozen"])})
    save_fence(data)
    print(f"ROLLBACK RECORDED: to '{target}' ({distance} step back, "
          f"{len(chosen['frozen'])} frozen files in its manifest)")
    return 0


def cmd_status(args, data):
    print(f"generation {data['generation']} · retired tokens: "
          f"{len(data['retired'])} · rollbacks: {len(data['rollbacks'])}")
    return 0


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 2
    routes = {"init": cmd_init, "check": cmd_check,
              "succeed": cmd_succeed, "rollback": cmd_rollback,
              "status": cmd_status}
    handler = routes.get(args[0])
    if handler is None:
        print(__doc__)
        return 2
    if args[0] == "init":
        return handler(args[1:])
    data = load_fence()
    if data is None:
        print("NOT-RUN: no fence.json — run init first")
        return 2
    return handler(args[1:], data)


if __name__ == "__main__":
    sys.exit(main())
