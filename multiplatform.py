#!/usr/bin/env python3
"""THE JACKET - Multi-Platform Runner.

One piece of content, several platforms at once, same concepts everywhere:
verify first, know each venue's rules, respect the pace, label AI honestly,
record every post. This runner sits ON TOP of gatekeeper.py and calls its
own functions - it never re-implements the gate.

For each venue on a run sheet it checks, in order:
  1. the gatekeeper's verdict (item verified + venue rules on record)
  2. the venue's format rules, IF you put them in the config under
     "venue_extras" (hashtag cap, links-in-body, AI disclosure line)
  3. the pace rule: the same item never spreads across venues faster
     than the per-venue minimum gap you set (in days)

Only venues that pass everything are CLEAR. record_run() then logs the
posts that actually went up through the gatekeeper's own state format.
Refuses to record a venue whose plan was STOP.

Pure standard library. No network. No credentials.
"""

from __future__ import annotations

import datetime as _dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gatekeeper as gk


def _parse_date(text):
    return _dt.date.fromisoformat(text)


def pace_reasons(item, venue, date, gap):
    """All pace-violation messages for one venue (empty list if none).

    The pace rule: the same item never spreads to another venue faster
    than the per-venue minimum gap (in days). Posts to the venue itself
    do not count.
    """
    found = []
    if not gap or item is None:
        return found
    try:
        run_date = _parse_date(date)
    except (TypeError, ValueError):
        return ["pace: the run date %r is not a valid date — "
                "pace could not be verified" % (date,)]
    posts = item.get("posts", [])
    if not isinstance(posts, list):
        return ["pace: the item's posts record is not a list — "
                "pace could not be verified"]
    for post in posts:
        if not isinstance(post, dict):
            continue
        if post.get("venue") == venue:
            continue
        try:
            posted_date = _parse_date(post.get("date"))
        except (TypeError, ValueError):
            found.append("pace: a post to %s carries the unreadable "
                "date %r — pace could not be verified for it"
                % (post.get("venue"), post.get("date")))
            continue
        delta = (run_date - posted_date).days
        if 0 <= delta < gap:
            message = ("pace: posted to %s on %s, only %dd ago "
                "(< %dd gap)" % (post["venue"], post["date"], delta, gap))
            found.append(message)
    return found


def plan_run(cfg, state, item_id, venues, date, pace_gap_days=None,
             hashtags=0, has_link_in_body=False, is_ai=False,
             ai_disclosure_included=False):
    """One plan dict per venue: {"venue", "verdict", "reasons"}."""
    pace_gap_days = pace_gap_days or {}
    extras = cfg.get("venue_extras", {})
    plans = []
    items = state.get("items")
    item = items.get(item_id) if isinstance(items, dict) else None
    for venue in venues:
        reasons = []
        ok, why = gk.canpost_reason(cfg, state, item_id, venue)
        if not ok:
            reasons.extend(why)
        venue_extras = extras.get(venue, {})
        cap = venue_extras.get("max_hashtags")
        if cap is not None and not isinstance(cap, (int, float)):
            reasons.append("this venue's hashtag cap %r is not a "
                "number — the cap could not be checked" % (cap,))
        elif cap is not None and hashtags > cap:
            reasons.append("hashtags %d over this venue's cap %d"
                % (hashtags, cap))
        if has_link_in_body and venue_extras.get("links_in_body") is False:
            reasons.append("links do not ride in this venue's post body "
                "(move the link to a comment)")
        if is_ai and venue_extras.get("ai_disclosure") == "caption_top" \
                and not ai_disclosure_included:
            reasons.append("AI item: disclosure line must ride at the "
                "top of the caption")
        gap = pace_gap_days.get(venue, 0)
        reasons.extend(pace_reasons(item, venue, date, gap))
        plan = {"venue": venue,
                "verdict": "STOP" if reasons else "CLEAR",
                "reasons": reasons}
        plans.append(plan)
    return plans


def record_run(cfg, cfg_path, state, item_id, plans, date, urls):
    """Log posts that went up. urls: {venue: url}. Saves state."""
    done = []
    for plan in plans:
        venue = plan["venue"]
        if venue not in urls:
            continue
        if plan["verdict"] != "CLEAR":
            raise ValueError(
                "refusing to record %s: plan was STOP (%s)"
                % (venue, "; ".join(plan["reasons"])))
        items = state.get("items")
        if not isinstance(items, dict) or item_id not in items:
            raise ValueError(
                "refusing to record %s: no such item: %s" % (venue, item_id))
        state["items"][item_id].setdefault("posts", []).append(
            {"venue": venue, "date": date, "url": urls[venue]})
        done.append(venue)
    if done:
        gk.save_state(cfg, cfg_path, state)
    return done


def format_plans(plans):
    out = []
    for plan in plans:
        if plan["verdict"] == "CLEAR":
            out.append("%s: CLEAR" % plan["venue"])
        else:
            out.append("%s: STOP - %s" % (plan["venue"], "; ".join(plan["reasons"])))
    return "\n".join(out)


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    cfg_path = os.path.join(here, "gate-config.json")
    cfg = gk.load_config(cfg_path)
    state = gk.load_state(cfg, cfg_path)
    print("multiplatform runner ready - venues on record:",
          ", ".join(sorted(state["venues"])))
