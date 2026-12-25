#!/usr/bin/env python3
"""THE JACKET — Patrol.

A watchdog skeleton. Reads the gatekeeper's state file and the post log
inside it, and reports violations of three laws:

  1. UNVERIFIED POST — an item was posted while not `verified`
     (judged on the readings currently on record).
  2. DOUBLE POST — the same item was posted twice to the same venue
     on the same day.
  3. UNREAD VENUE — a post went to a venue with no rules-read date
     on record.

Quiet when clean: prints nothing and exits 0. When it barks, it prints
one line per violation and exits 1 — so it can run from cron or a
scheduler and only ever speak when something is wrong.

Usage:
  patrol.py [--config PATH]

Python standard library only. Keep it small; when a violation class
recurs, the fix is a better gate, not a louder dog.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gatekeeper import load_config, load_state, status_of  # noqa: E402


def violations(cfg, st):
    out = []
    for item_id, item in sorted(st["items"].items()):
        status, _, _ = status_of(cfg, item)
        seen = {}
        for post in item.get("posts", []):
            venue, d, url = post["venue"], post["date"], post["url"]
            if status != "verified":
                out.append(
                    "UNVERIFIED POST: %s posted to %s on %s while %s (%s)"
                    % (item_id, venue, d, status, url))
            if not st["venues"].get(venue, {}).get("rules_read"):
                out.append(
                    "UNREAD VENUE: %s posted to %s on %s, but %s has no "
                    "rules-read date on record (%s)"
                    % (item_id, venue, d, venue, url))
            key = (venue, d)
            if key in seen:
                out.append(
                    "DOUBLE POST: %s posted to %s twice on %s (%s and %s)"
                    % (item_id, venue, d, seen[key], url))
            else:
                seen[key] = url
    return out


def main(argv):
    args = list(argv)
    cfg_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "gate-config.json")
    if "--config" in args:
        i = args.index("--config")
        cfg_path = args[i + 1]
        del args[i:i + 2]
    cfg = load_config(cfg_path)
    st = load_state(cfg, cfg_path)
    bad = violations(cfg, st)
    for line in bad:
        print(line)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
