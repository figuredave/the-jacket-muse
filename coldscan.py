#!/usr/bin/env python3
"""COLDSCAN - the cold-eyes check. Part of The Jacket (David Morales, 2026).
Born from a simple law: a claim or an invitation aimed at strangers needs a
picture next to it that lets them relate - the thumbnail principle, applied
to every post. And the first picture to reach for is the one already on hand.
For each Facebook post id in coldscan_ids.txt, reads the post AT THE SOURCE
and flags cold-facing posts (words aimed at strangers: asks, invitations,
announcements, releases) that carry NO picture. A scan that reads 0 posts
reports NOT-RUN, never CLEAN - a checker measuring nothing proves nothing."""
import json, subprocess, sys
COLD = ["join","download","github","free","invite","calling","wear it","improve it","my own code","public"]
import sys as _s
ids = _s.argv[1:]
if not ids:
    try: ids = [l.strip() for l in open("coldscan_ids.txt") if l.strip()]
    except FileNotFoundError: ids = []
except FileNotFoundError: ids = []
gaps=[]; checked=0
for pid in ids:
    r = subprocess.run(["/opt/hatch/bin/facebook-cli","post","get","--post-id",pid],capture_output=True,text=True)
    try: d = json.loads(r.stdout)
    except Exception: continue
    posts = d.get("posts") or []
    if not posts: continue
    p = posts[0]; checked += 1
    msg = (p.get("post_caption") or "")
    has_pic = bool(p.get("media_type"))
    if any(k in msg.lower() for k in COLD) and not has_pic:
        gaps.append(pid)
print(f"checked {checked} posts at the source")
for pid in gaps: print(f"GAP no-picture cold-facing: {pid}")
print("RESULT:", "NOT-RUN" if checked==0 else ("CLEAN" if not gaps else f"{len(gaps)} GAP(S)"))
