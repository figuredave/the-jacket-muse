#!/usr/bin/env python3
"""THE JACKET — Gatekeeper.

A config-driven verification gate for a one-person multi-platform system.

An item is `verified` ONLY when every required reading named in
gate-config.json reads its pass value. Readings are specific values read
at the original source — never booleans, never memories.

An item may be posted to a venue only when:
  1. the item is verified, AND
  2. the venue's rules are on record (a rules-read date exists).

Every post is logged with its date and URL. `posted` always logs — even
a post that should not have happened — because a log that only records
compliant behavior can never catch a violation. patrol.py reads the log.

Usage:
  gatekeeper.py [--config PATH] add <id> <name...>
  gatekeeper.py [--config PATH] set <id> <check> <value>
  gatekeeper.py [--config PATH] check <id>
  gatekeeper.py [--config PATH] canpost <id> <venue> [YYYY-MM-DD]
  gatekeeper.py [--config PATH] posted <id> <venue> <YYYY-MM-DD> <url>
  gatekeeper.py [--config PATH] venue <name> <rules_read YYYY-MM-DD>
  gatekeeper.py [--config PATH] status

State lives in the JSON file named by "state_file" in the config,
resolved relative to the config file. Python standard library only.
"""

import json
import os
import sys


def load_config(path):
    try:
        with open(path, encoding="utf-8") as f:
            cfg = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("could not read the config %s (%s)" % (path, exc))
    if not isinstance(cfg, dict):
        raise ValueError("the config %s does not hold a config object" % path)
    checks = cfg.get("checks")
    if not isinstance(checks, list) or not checks:
        raise ValueError("the config %s defines no checks" % path)
    for chk in checks:
        if not isinstance(chk, dict) or "name" not in chk \
                or "pass_value" not in chk:
            raise ValueError(
                "the config %s has a check with no name/pass_value" % path)
    if "venues" in cfg and not isinstance(cfg["venues"], list):
        raise ValueError("the config %s venues entry is not a list" % path)
    return cfg


def state_path(cfg, cfg_path):
    state_file = cfg.get("state_file", "gate-state.json")
    if os.path.isabs(state_file):
        return state_file
    return os.path.join(os.path.dirname(os.path.abspath(cfg_path)), state_file)


def load_state(cfg, cfg_path):
    path = state_path(cfg, cfg_path)
    if not os.path.exists(path):
        return {
            "items": {},
            "venues": {v: {"rules_read": None} for v in cfg.get("venues", [])},
        }
    try:
        with open(path, encoding="utf-8") as f:
            state = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("could not read the state file %s (%s)" % (path, exc))
    if not isinstance(state, dict):
        raise ValueError("the state file %s does not hold a state object"
                         % path)
    state.setdefault("items", {})
    state.setdefault("venues", {})
    if not isinstance(state["items"], dict) \
            or not isinstance(state["venues"], dict):
        raise ValueError("the state file %s has items/venues that are not "
                         "objects" % path)
    for item_id, item in state["items"].items():
        if not isinstance(item, dict):
            raise ValueError("the state file %s holds an item %r that is "
                             "not an object" % (path, item_id))
    for venue_name, venue in state["venues"].items():
        if not isinstance(venue, dict):
            raise ValueError("the state file %s holds a venue %r that is "
                             "not an object" % (path, venue_name))
    return state


def save_state(cfg, cfg_path, state):
    path = state_path(cfg, cfg_path)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=1, sort_keys=True)


def get_item(state, item_id):
    """Return the stored item for item_id, or None if there is none."""
    items = state.get("items")
    if not isinstance(items, dict):
        return None
    return items.get(item_id)


def posts_of(item):
    """The item's post log as a list — empty when the recorded log
    is not a list (patrol is the one that barks about that)."""
    posts = item.get("posts", [])
    return posts if isinstance(posts, list) else []


def get_item_or_fail(state, item_id):
    """Return the item, printing the FAIL line if there is none."""
    item = get_item(state, item_id)
    if item is None:
        print("FAIL: no such item: %s" % item_id)
    return item


def status_of(cfg, item):
    """Return (status, wrong, missing).

    verified  — every required reading reads its pass value.
    blocked   — at least one reading exists and is NOT the pass value.
    unverified— no wrong readings, but at least one reading is missing.
    """
    readings = item.get("readings", {})
    if not isinstance(readings, dict):
        # A readings entry that is not an object holds no readings:
        # the item reads as unverified, never verified.
        readings = {}
    wrong, missing = [], []
    for chk in cfg["checks"]:
        name, pv = chk["name"], chk["pass_value"]
        if name not in readings:
            missing.append(name)
        elif readings[name] != pv:
            wrong.append("%s=%r (pass value is %r)" % (name, readings[name], pv))
    if wrong:
        return "blocked", wrong, missing
    if missing:
        return "unverified", wrong, missing
    return "verified", wrong, missing


def canpost_reason(cfg, state, item_id, venue):
    """Return (ok, [reasons]). Empty reasons == PASS."""
    reasons = []
    item = get_item(state, item_id)
    if item is None:
        return False, ["no such item: %s" % item_id]
    venues = state.get("venues")
    if not isinstance(venues, dict) or venue not in venues:
        return False, ["no such venue: %s" % venue]
    status, wrong, missing = status_of(cfg, item)
    if status != "verified":
        reasons.append("item is %s" % status)
        for wrong_reading in wrong:
            reasons.append("reading fails: " + wrong_reading)
        for missing_reading in missing:
            reasons.append("reading missing: " + missing_reading)
    venue_record = venues[venue]
    rules_read = venue_record.get("rules_read") \
        if isinstance(venue_record, dict) else None
    if not rules_read:
        reasons.append("venue %s has no rules-read date on record" % venue)
    return (not reasons), reasons


def main(argv):
    args = list(argv)
    here = os.path.dirname(os.path.abspath(__file__))
    cfg_path = os.path.join(here, "gate-config.json")
    if "--config" in args:
        i = args.index("--config")
        if i + 1 >= len(args):
            print("usage: gatekeeper.py --config PATH <command> ...")
            return 2
        cfg_path = args[i + 1]
        del args[i:i + 2]
    if not args:
        print(__doc__)
        return 2
    try:
        cfg = load_config(cfg_path)
        state = load_state(cfg, cfg_path)
    except ValueError as exc:
        print("FAIL: %s" % exc)
        return 2
    cmd = args[0]

    if cmd == "add":
        if len(args) < 3:
            print("usage: add <id> <name...>")
            return 2
        item_id, name = args[1], " ".join(args[2:])
        if item_id in state["items"]:
            print("FAIL: item already exists: %s" % item_id)
            return 1
        state["items"][item_id] = {"name": name, "readings": {}, "posts": []}
        save_state(cfg, cfg_path, state)
        print("added %s: %s" % (item_id, name))
        return 0

    if cmd == "set":
        if len(args) != 4:
            print("usage: set <id> <check> <value>")
            return 2
        item_id, check, value = args[1], args[2], args[3]
        known = [c["name"] for c in cfg["checks"]]
        if check not in known:
            print("FAIL: unknown check %r (config defines: %s)"
                  % (check, ", ".join(known)))
            return 1
        item = get_item_or_fail(state, item_id)
        if item is None: return 1
        if not isinstance(item.get("readings", {}), dict):
            print("FAIL: item %s has readings that are not an object"
                  % item_id)
            return 1
        item.setdefault("readings", {})[check] = value
        save_state(cfg, cfg_path, state)
        status, _, _ = status_of(cfg, item)
        print("%s %s = %r -> item is %s" % (item_id, check, value, status))
        return 0

    if cmd == "check":
        if len(args) != 2:
            print("usage: check <id>")
            return 2
        item = get_item_or_fail(state, args[1])
        if item is None: return 1
        status, wrong, missing = status_of(cfg, item)
        print("%s — %s" % (args[1], item.get("name", "")))
        print("status: %s" % status)
        for check_entry in cfg["checks"]:
            value = item.get("readings", {}).get(check_entry["name"])
            print("  %s: %r" % (check_entry["name"], value))
        for wrong_reading in wrong:
            print("  FAILS: " + wrong_reading)
        for missing_reading in missing:
            print("  MISSING: " + missing_reading)
        print("posts: %d" % len(posts_of(item)))
        return 0

    if cmd == "canpost":
        if len(args) not in (3, 4):
            print("usage: canpost <id> <venue> [YYYY-MM-DD]")
            return 2
        ok, reasons = canpost_reason(cfg, state, args[1], args[2])
        if ok:
            print("PASS: %s may post to %s" % (args[1], args[2]))
            return 0
        print("FAIL: %s may NOT post to %s" % (args[1], args[2]))
        for reason in reasons:
            print("  - " + reason)
        return 1

    if cmd == "posted":
        if len(args) != 5:
            print("usage: posted <id> <venue> <YYYY-MM-DD> <url>")
            return 2
        item_id, venue, date, url = args[1], args[2], args[3], args[4]
        item = get_item_or_fail(state, item_id)
        if item is None: return 1
        if venue not in state["venues"]:
            print("FAIL: no such venue: %s" % venue)
            return 1
        if not isinstance(item.get("posts", []), list):
            print("FAIL: item %s has a posts record that is not a list"
                  % item_id)
            return 1
        item.setdefault("posts", []).append(
            {"venue": venue, "date": date, "url": url})
        save_state(cfg, cfg_path, state)
        ok, reasons = canpost_reason(cfg, state, item_id, venue)
        if ok:
            print("logged post: %s -> %s on %s" % (item_id, venue, date))
        else:
            print("logged post: %s -> %s on %s  ** WARNING: this post did "
                  "not pass the gate (%s) — patrol will flag it **"
                  % (item_id, venue, date, "; ".join(reasons)))
        return 0

    if cmd == "venue":
        if len(args) != 3:
            print("usage: venue <name> <rules_read YYYY-MM-DD>")
            return 2
        name, date = args[1], args[2]
        if name not in state["venues"]:
            print("FAIL: no such venue: %s (config venues: %s)"
                  % (name, ", ".join(sorted(state["venues"]))))
            return 1
        state["venues"][name]["rules_read"] = date
        save_state(cfg, cfg_path, state)
        print("venue %s: rules read %s" % (name, date))
        return 0

    if cmd == "status":
        counts = {"verified": 0, "unverified": 0, "blocked": 0}
        posts = 0
        for item in state["items"].values():
            item_status, _, _ = status_of(cfg, item)
            counts[item_status] += 1
            posts += len(posts_of(item))
        print("items: %d (verified %d, unverified %d, blocked %d)"
              % (len(state["items"]), counts["verified"],
                 counts["unverified"], counts["blocked"]))
        print("posts logged: %d" % posts)
        for venue_name in sorted(state["venues"]):
            print("venue %s: rules_read %s"
                  % (venue_name, state["venues"][venue_name].get("rules_read")))
        return 0

    print("unknown command: %s" % cmd)
    print(__doc__)
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except OSError as exc:
        print("FAIL: a file could not be read or written (%s)" % exc)
        sys.exit(2)
