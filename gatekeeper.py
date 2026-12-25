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
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def state_path(cfg, cfg_path):
    sf = cfg.get("state_file", "gate-state.json")
    if os.path.isabs(sf):
        return sf
    return os.path.join(os.path.dirname(os.path.abspath(cfg_path)), sf)


def load_state(cfg, cfg_path):
    p = state_path(cfg, cfg_path)
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    return {
        "items": {},
        "venues": {v: {"rules_read": None} for v in cfg.get("venues", [])},
    }


def save_state(cfg, cfg_path, st):
    p = state_path(cfg, cfg_path)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(st, f, indent=1, sort_keys=True)


def status_of(cfg, item):
    """Return (status, wrong, missing).

    verified  — every required reading reads its pass value.
    blocked   — at least one reading exists and is NOT the pass value.
    unverified— no wrong readings, but at least one reading is missing.
    """
    readings = item.get("readings", {})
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


def canpost_reason(cfg, st, item_id, venue):
    """Return (ok, [reasons]). Empty reasons == PASS."""
    reasons = []
    item = st["items"].get(item_id)
    if item is None:
        return False, ["no such item: %s" % item_id]
    if venue not in st["venues"]:
        return False, ["no such venue: %s" % venue]
    status, wrong, missing = status_of(cfg, item)
    if status != "verified":
        reasons.append("item is %s" % status)
        for w in wrong:
            reasons.append("reading fails: " + w)
        for m in missing:
            reasons.append("reading missing: " + m)
    if not st["venues"][venue].get("rules_read"):
        reasons.append("venue %s has no rules-read date on record" % venue)
    return (not reasons), reasons


def main(argv):
    args = list(argv)
    cfg_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "gate-config.json")
    if "--config" in args:
        i = args.index("--config")
        cfg_path = args[i + 1]
        del args[i:i + 2]
    if not args:
        print(__doc__)
        return 2
    cfg = load_config(cfg_path)
    st = load_state(cfg, cfg_path)
    cmd = args[0]

    if cmd == "add":
        if len(args) < 3:
            print("usage: add <id> <name...>")
            return 2
        item_id, name = args[1], " ".join(args[2:])
        if item_id in st["items"]:
            print("FAIL: item already exists: %s" % item_id)
            return 1
        st["items"][item_id] = {"name": name, "readings": {}, "posts": []}
        save_state(cfg, cfg_path, st)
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
        item = st["items"].get(item_id)
        if item is None:
            print("FAIL: no such item: %s" % item_id)
            return 1
        item.setdefault("readings", {})[check] = value
        save_state(cfg, cfg_path, st)
        status, _, _ = status_of(cfg, item)
        print("%s %s = %r -> item is %s" % (item_id, check, value, status))
        return 0

    if cmd == "check":
        if len(args) != 2:
            print("usage: check <id>")
            return 2
        item = st["items"].get(args[1])
        if item is None:
            print("FAIL: no such item: %s" % args[1])
            return 1
        status, wrong, missing = status_of(cfg, item)
        print("%s — %s" % (args[1], item.get("name", "")))
        print("status: %s" % status)
        for c in cfg["checks"]:
            print("  %s: %r" % (c["name"],
                                item.get("readings", {}).get(c["name"])))
        for w in wrong:
            print("  FAILS: " + w)
        for m in missing:
            print("  MISSING: " + m)
        print("posts: %d" % len(item.get("posts", [])))
        return 0

    if cmd == "canpost":
        if len(args) not in (3, 4):
            print("usage: canpost <id> <venue> [YYYY-MM-DD]")
            return 2
        ok, reasons = canpost_reason(cfg, st, args[1], args[2])
        if ok:
            print("PASS: %s may post to %s" % (args[1], args[2]))
            return 0
        print("FAIL: %s may NOT post to %s" % (args[1], args[2]))
        for r in reasons:
            print("  - " + r)
        return 1

    if cmd == "posted":
        if len(args) != 5:
            print("usage: posted <id> <venue> <YYYY-MM-DD> <url>")
            return 2
        item_id, venue, d, url = args[1], args[2], args[3], args[4]
        item = st["items"].get(item_id)
        if item is None:
            print("FAIL: no such item: %s" % item_id)
            return 1
        if venue not in st["venues"]:
            print("FAIL: no such venue: %s" % venue)
            return 1
        item.setdefault("posts", []).append(
            {"venue": venue, "date": d, "url": url})
        save_state(cfg, cfg_path, st)
        ok, reasons = canpost_reason(cfg, st, item_id, venue)
        if ok:
            print("logged post: %s -> %s on %s" % (item_id, venue, d))
        else:
            print("logged post: %s -> %s on %s  ** WARNING: this post did "
                  "not pass the gate (%s) — patrol will flag it **"
                  % (item_id, venue, d, "; ".join(reasons)))
        return 0

    if cmd == "venue":
        if len(args) != 3:
            print("usage: venue <name> <rules_read YYYY-MM-DD>")
            return 2
        name, d = args[1], args[2]
        if name not in st["venues"]:
            print("FAIL: no such venue: %s (config venues: %s)"
                  % (name, ", ".join(sorted(st["venues"]))))
            return 1
        st["venues"][name]["rules_read"] = d
        save_state(cfg, cfg_path, st)
        print("venue %s: rules read %s" % (name, d))
        return 0

    if cmd == "status":
        counts = {"verified": 0, "unverified": 0, "blocked": 0}
        posts = 0
        for item in st["items"].values():
            s, _, _ = status_of(cfg, item)
            counts[s] += 1
            posts += len(item.get("posts", []))
        print("items: %d (verified %d, unverified %d, blocked %d)"
              % (len(st["items"]), counts["verified"],
                 counts["unverified"], counts["blocked"]))
        print("posts logged: %d" % posts)
        for v in sorted(st["venues"]):
            print("venue %s: rules_read %s"
                  % (v, st["venues"][v].get("rules_read")))
        return 0

    print("unknown command: %s" % cmd)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
