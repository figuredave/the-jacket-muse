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


def violations(cfg, state):
    out = []
    for item_id, item in sorted(state["items"].items()):
        status, _, _ = status_of(cfg, item)
        seen = {}
        posts = item.get("posts", [])
        if not isinstance(posts, list):
            out.append("MALFORMED POSTS: %s has a posts entry that is "
                       "not a list: %r" % (item_id, posts))
            posts = []
        for post in posts:
            if not isinstance(post, dict) or not all(
                    key in post for key in ("venue", "date", "url")):
                out.append("MALFORMED POST: %s has a post record that is "
                           "not a complete venue/date/url object: %r"
                           % (item_id, post))
                continue
            venue, date, url = post["venue"], post["date"], post["url"]
            if status != "verified":
                message = "UNVERIFIED POST: %s posted to %s on %s while %s (%s)" % (item_id, venue, date, status, url)
                out.append(message)
            if not state["venues"].get(venue, {}).get("rules_read"):
                message = "UNREAD VENUE: %s posted to %s on %s, but %s has no rules-read date on record (%s)" % (item_id, venue, date, venue, url)
                out.append(message)
            key = (venue, date)
            if key in seen:
                message = "DOUBLE POST: %s posted to %s twice on %s (%s and %s)" % (item_id, venue, date, seen[key], url)
                out.append(message)
            else:
                seen[key] = url
    return out


def main(argv):
    args = list(argv)
    here = os.path.dirname(os.path.abspath(__file__))
    cfg_path = os.path.join(here, "gate-config.json")
    if "--config" in args:
        i = args.index("--config")
        if i + 1 >= len(args):
            print("usage: patrol.py --config PATH")
            return 2
        cfg_path = args[i + 1]
        del args[i:i + 2]
    try:
        cfg = load_config(cfg_path)
        state = load_state(cfg, cfg_path)
    except ValueError as exc:
        print("UNREADABLE STATE: %s" % exc)
        return 2
    bad = violations(cfg, state)
    for line in bad:
        print(line)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
