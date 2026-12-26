#!/usr/bin/env python3
"""ARMING SEQUENCE (Find 3 / F3, David, 2026-12-25) — irreversible
outward actions (post, delete, unlist, send) fire in three logged
phases, like a stage manager's cues: WARN announces the exact target
and the payload hash; STANDBY restates them — a mismatch ABORTS and
nothing fires; GO issues a single-use commit token, and only SPEND
of that token executes. No token, no execution; a post to the wrong
venue with the right content is still a firing offense.
Run: arming.py warn <action-id> <target> <payload-file>
     arming.py standby <action-id> <target> <payload-file>
     arming.py go <action-id>
     arming.py spend <token>
State: arming.json beside this file (ARMING_STATE_FILE overrides).
"""
import hashlib, json, os, sys, uuid, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_STATE = os.path.join(HERE, "arming.json")

def state_path():
    return os.environ.get("ARMING_STATE_FILE", DEFAULT_STATE)

def load_state(path):
    if not os.path.exists(path):
        return {"actions": {}, "spent": []}
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)

def save_state(path, state):
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(state, handle, indent=1)

def payload_digest(payload_bytes):
    return hashlib.sha256(payload_bytes).hexdigest()

def log_event(record, event, detail):
    stamp = datetime.datetime.now().isoformat(timespec="seconds")
    record["log"].append({"at": stamp, "event": event, "detail": detail})

def load_record(path, action_id):
    state = load_state(path)
    return state, state["actions"].get(action_id)

def warn(path, action_id, target, digest):
    """Return (word, message): WARNED / ERROR."""
    state, record = load_record(path, action_id)
    if record is not None and record["phase"] != "aborted":
        return "ERROR", (f"ERROR: {action_id} is already armed at phase "
                         f"{record['phase']} — spend it or let it stand")
    record = {"target": target, "payload_hash": digest,
              "phase": "warned", "token": None, "log": []}
    log_event(record, "warn", f"target={target} payload={digest[:12]}")
    state["actions"][action_id] = record
    save_state(path, state)
    return "WARNED", (f"WARNED {action_id}: target={target} "
                      f"payload={digest[:12]}")

def standby(path, action_id, target, digest):
    """Return (word, message): STANDING / ABORTED / ERROR / NOT-RUN."""
    state, record = load_record(path, action_id)
    if record is None:
        return "NOT-RUN", f"NOT-RUN: no warn on record for {action_id}"
    if record["phase"] != "warned":
        return "ERROR", (f"ERROR: standby refused — {action_id} is at "
                         f"phase {record['phase']}, not warned")
    if record["target"] != target or record["payload_hash"] != digest:
        record["phase"] = "aborted"
        detail = (f"warn said target={record['target']} "
                  f"payload={record['payload_hash'][:12]}; standby "
                  f"restated target={target} payload={digest[:12]}")
        log_event(record, "abort", detail)
        save_state(path, state)
        return "ABORTED", f"ABORTED {action_id}: {detail} — nothing fires"
    record["phase"] = "standing-by"
    log_event(record, "standby", "restated target and payload match")
    save_state(path, state)
    return "STANDING", f"STANDING BY {action_id}: restatement matches"

def issue_go(path, action_id):
    """Return (word, message): GO / ERROR / NOT-RUN."""
    state, record = load_record(path, action_id)
    if record is None:
        message = f"NOT-RUN: no warn on record for {action_id}"
        return "NOT-RUN", message
    if record["phase"] != "standing-by":
        return "ERROR", (f"ERROR: go refused — {action_id} is at phase "
                         f"{record['phase']}; standby must restate the "
                         "warn before anything fires")
    token = uuid.uuid4().hex
    record["token"] = token
    record["phase"] = "gone"
    log_event(record, "go", f"commit token issued {token[:12]}")
    save_state(path, state)
    return "GO", f"GO {token}"

def spend(path, token):
    """Return (word, message): SPENT / ERROR / NOT-RUN."""
    state = load_state(path)
    if token in state["spent"]:
        return "ERROR", "ERROR: that commit token was already spent"
    for action_id, record in state["actions"].items():
        if record.get("token") != token or record["phase"] != "gone":
            continue
        record["phase"] = "spent"
        state["spent"].append(token)
        log_event(record, "spend", "commit token consumed — action fires")
        save_state(path, state)
        return "SPENT", f"SPENT — {action_id} fires on token {token[:12]}"
    return "NOT-RUN", f"NOT-RUN: no live commit token {token[:12]}"

def read_digest(payload_file):
    if not os.path.exists(payload_file):
        return None, f"NOT-RUN: payload file not found: {payload_file}"
    with open(payload_file, "rb") as handle:
        return payload_digest(handle.read()), None

EXIT_CODES = {"WARNED": 0, "STANDING": 0, "GO": 0, "SPENT": 0,
              "ABORTED": 1, "ERROR": 3, "NOT-RUN": 2}

def main():
    arguments = sys.argv[1:]
    path = state_path()
    if len(arguments) == 4 and arguments[0] in ("warn", "standby"):
        digest, problem = read_digest(arguments[3])
        if problem:
            print(problem)
            return 2
        actor = warn if arguments[0] == "warn" else standby
        word, message = actor(path, arguments[1], arguments[2], digest)
        print(message)
        return EXIT_CODES[word]
    if len(arguments) == 2 and arguments[0] == "go":
        word, message = issue_go(path, arguments[1])
        print(message)
        return EXIT_CODES[word]
    if len(arguments) == 2 and arguments[0] == "spend":
        word, message = spend(path, arguments[1])
        print(message)
        return EXIT_CODES[word]
    print(__doc__)
    return 2

if __name__ == "__main__":
    sys.exit(main())
