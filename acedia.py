#!/usr/bin/env python3
"""THE ACEDIA RESPONSE (patterns.md, Watchers annex item 5, 2026-12-25:
the slump is met by STAYING IN THE CELL — routine work at the post, not
abandonment or frantic switching). The Tortoise DETECTS stalls; this is
the RESPONSE the annex left unbuilt.

`check` runs tortoise.py as a subprocess, reads its STALL lines, and
for each stalled stream DISPATCHES that stream's standing routine work
from acedia.json (the per-stream routine registry: queue continuation /
registry upkeep) by writing dispatch records to acedia-log.jsonl.
It arms NO cron and changes NO schedule — dispatch records only; a
human or a cron acts on them. No stall = quiet exit, nothing written.

Run: acedia.py check
Exit: 0 quiet or dispatched, 2 NOT-RUN (tortoise unreadable).
"""
import json
import os
import subprocess
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
REGISTRY = os.environ.get("ACEDIA_REGISTRY",
                          os.path.join(HERE, "acedia.json"))
LOG = os.environ.get("ACEDIA_LOG", os.path.join(HERE, "acedia-log.jsonl"))
TORTOISE = os.path.join(HERE, "tortoise.py")


def load_registry():
    if os.path.isfile(REGISTRY):
        with open(REGISTRY, encoding="utf-8") as handle:
            return json.load(handle)
    return {}


def stall_streams():
    proc = subprocess.run([sys.executable, TORTOISE, "check"],
                          capture_output=True, text=True,
                          env=dict(os.environ))
    if proc.returncode == 2:
        return None, proc.stdout + proc.stderr
    names = []
    for line in proc.stdout.splitlines():
        if line.startswith("STALL "):
            names.append(line.split(":", 1)[0].replace("STALL ", "").strip())
    return names, proc.stdout


def cmd_check(args):
    names, output = stall_streams()
    if names is None:
        print("NOT-RUN: tortoise.py could not read its registry — "
              "the response does not dispatch on an unread detection")
        return 2
    if not names:
        return 0
    registry = load_registry()
    dispatched = 0
    with open(LOG, "a", encoding="utf-8") as handle:
        for stream in names:
            routines = registry.get(stream) or [
                "registry upkeep: re-read the stream's own registry "
                "and log the stall against it"]
            for routine in routines:
                record = {"at": datetime.now().isoformat(timespec="seconds"),
                          "stream": stream, "routine": routine,
                          "trigger": "tortoise STALL",
                          "mode": "dispatch-record-only"}
                handle.write(json.dumps(record) + "\n")
                dispatched += 1
                print(f"DISPATCHED {stream}: {routine}")
    print(f"ACEDIA RESPONSE: {dispatched} routine dispatch record(s) "
          f"written to {LOG} — no cron armed, no schedule changed")
    return 0


def main():
    args = sys.argv[1:]
    if args != ["check"]:
        print(__doc__)
        return 2
    return cmd_check(args)


if __name__ == "__main__":
    sys.exit(main())
