#!/usr/bin/env python3
"""IDEMPOTENCY KEYS (Find 23 / S5, David, 2026-12-25) — every outward
action (post, send, unlist, upload) carries a key built from its
action + target + payload. A retry after a timeout, a crash, or a lost
confirmation looks the key up FIRST: a completed key replays its
recorded result instead of acting again; a begun key reports itself
in-progress; the same action+target with a DIFFERENT payload is a
hard error — two operations wearing one name. The retry stops being
a decision at all.
Run: idem.py begin <action> <target> <payload-file>
     idem.py complete <token> <result text>
State: idem.json beside this file (IDEM_STATE_FILE overrides, for tests).
"""
import hashlib, json, os, sys, uuid, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_STATE = os.path.join(HERE, "idem.json")

def state_path():
    return os.environ.get("IDEM_STATE_FILE", DEFAULT_STATE)

def load_state(path):
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)

def save_state(path, state):
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(state, handle, indent=1)

def operation_key(action, target):
    material = f"{action}\n{target}"
    return hashlib.sha256(material.encode("utf-8")).hexdigest()

def payload_digest(payload_bytes):
    return hashlib.sha256(payload_bytes).hexdigest()

def begin(path, action, target, payload_bytes):
    """Return (word, message): NEW / EXISTING / ERROR."""
    state = load_state(path)
    key = operation_key(action, target)
    digest = payload_digest(payload_bytes)
    record = state.get(key)
    if record is None:
        token = uuid.uuid4().hex
        state[key] = {"action": action, "target": target,
                      "payload_hash": digest, "status": "begun",
                      "token": token, "result": None,
                      "begun_at": datetime.datetime.now()
                      .isoformat(timespec="seconds")}
        save_state(path, state)
        return "NEW", f"NEW {token} — intent recorded for {action} {target}"
    if record["payload_hash"] != digest:
        return "ERROR", (f"ERROR: {action} on {target} was already begun "
                         "with a DIFFERENT payload — refusing; two "
                         "operations are wearing one name")
    if record["status"] == "completed":
        return "EXISTING", (f"EXISTING — already completed, recorded "
                            f"result: {record['result']}")
    return "EXISTING", (f"EXISTING — already begun, still in progress "
                        f"(token {record['token']}); not re-executed")

def complete(path, token, result):
    """Return (word, message): COMPLETED / ERROR / NOT-RUN."""
    state = load_state(path)
    for record in state.values():
        if record["token"] != token:
            continue
        if record["status"] == "completed":
            return "ERROR", "ERROR: that token's operation already completed"
        record["status"] = "completed"
        record["result"] = result
        record["completed_at"] = datetime.datetime.now() \
            .isoformat(timespec="seconds")
        save_state(path, state)
        return "COMPLETED", f"COMPLETED — result recorded for token {token}"
    return "NOT-RUN", f"NOT-RUN: no begun operation carries token {token}"

def read_payload(arguments):
    payload_file = arguments[2]
    if not os.path.exists(payload_file):
        return None, f"NOT-RUN: payload file not found: {payload_file}"
    with open(payload_file, "rb") as handle:
        return handle.read(), None

def main():
    arguments = sys.argv[1:]
    path = state_path()
    if len(arguments) == 4 and arguments[0] == "begin":
        payload_bytes, problem = read_payload(arguments[1:])
        if problem:
            print(problem)
            return 2
        word, message = begin(path, arguments[1], arguments[2],
                              payload_bytes)
        print(message)
        return 3 if word == "ERROR" else 0
    if len(arguments) >= 3 and arguments[0] == "complete":
        word, message = complete(path, arguments[1],
                                 " ".join(arguments[2:]))
        print(message)
        return {"COMPLETED": 0, "ERROR": 3}.get(word, 2)
    print(__doc__)
    return 2

if __name__ == "__main__":
    sys.exit(main())
