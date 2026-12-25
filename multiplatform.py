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


def _d(text):
    return _dt.date.fromisoformat(text)


def plan_run(cfg, st, item_id, venues, date, pace_gap_days=None,
             hashtags=0, has_link_in_body=False, is_ai=False,
             ai_disclosure_included=False):
    """One plan dict per venue: {"venue", "verdict", "reasons"}."""
    pace_gap_days = pace_gap_days or {}
    extras = cfg.get("venue_extras", {})
    plans = []
    item = st["items"].get(item_id)
    for venue in venues:
        reasons = []
        ok, why = gk.canpost_reason(cfg, st, item_id, venue)
        if not ok:
            reasons.extend(why)
        ex = extras.get(venue, {})
        cap = ex.get("max_hashtags")
        if cap is not None and hashtags > cap:
            reasons.append("hashtags %d over this venue's cap %d"
                           % (hashtags, cap))
        if has_link_in_body and ex.get("links_in_body") is False:
            reasons.append("links do not ride in this venue's post body "
                           "(move the link to a comment)")
        if is_ai and ex.get("ai_disclosure") == "caption_top" \
                and not ai_disclosure_included:
            reasons.append("AI item: disclosure line must ride at the "
                           "top of the caption")
        gap = pace_gap_days.get(venue, 0)
        if gap and item is not None:
            for post in item.get("posts", []):
                if post["venue"] == venue:
                    continue
                delta = (_d(date) - _d(post["date"])).days
                if 0 <= delta < gap:
                    reasons.append(
                        "pace: posted to %s on %s, only %dd ago "
                        "(< %dd gap)" % (post["venue"], post["date"],
                                         delta, gap))
        plans.append({"venue": venue,
                      "verdict": "STOP" if reasons else "CLEAR",
                      "reasons": reasons})
    return plans


def record_run(cfg, cfg_path, st, item_id, plans, date, urls):
    """Log posts that went up. urls: {venue: url}. Saves state."""
    done = []
    for plan in plans:
        venue = plan["venue"]
        if venue not in urls:
            continue
        if plan["verdict"] != "CLEAR":
            raise ValueError("refusing to record %s: plan was STOP (%s)"
                             % (venue, "; ".join(plan["reasons"])))
        st["items"][item_id].setdefault("posts", []).append(
            {"venue": venue, "date": date, "url": urls[venue]})
        done.append(venue)
    if done:
        gk.save_state(cfg, cfg_path, st)
    return done


def format_plans(plans):
    out = []
    for p in plans:
        if p["verdict"] == "CLEAR":
            out.append("%s: CLEAR" % p["venue"])
        else:
            out.append("%s: STOP - %s" % (p["venue"], "; ".join(p["reasons"])))
    return "\n".join(out)


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    cfg_path = os.path.join(here, "gate-config.json")
    cfg = gk.load_config(cfg_path)
    st = gk.load_state(cfg, cfg_path)
    print("multiplatform runner ready - venues on record:",
          ", ".join(sorted(st["venues"])))
