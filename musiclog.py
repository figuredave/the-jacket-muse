#!/usr/bin/env python3
"""MUSICLOG — the music rotation, enforced (David's rule:
topics/copyright-rules.md MUSIC ROTATION, 2026-12-22 — never the
same song twice in a row across videos; every track logged before
the next music post is made). The registry (music-log.json) has
carried the law in its own text since it was created, with zero
entries logged and nothing checking a candidate track against the
last one used. This citizen is that check:

  musiclog.py check "<track>"   PASS unless the track is the one
                                used on the previous video
  musiclog.py log <date> <video_id> "<track>" "<artist>" "<fit>"
              ["<shelf>"]       appends an entry — and REFUSES if
                                the track repeats the previous one
  musiclog.py last              prints the most recent entry

SHELF (Words Hunt item 16): every entry carries a `shelf` field —
the cleared-shelf source the track came from, per
topics/copyright-rules.md: music ONLY from each platform's own
cleared shelves. The shelf values a posting run records are
"YouTube Shorts shelf", "YouTube Audio Library", "Reels shelf"
(Meta's licensed music for Reels) or "non-copyrighted-original".
A posting run calls `log` AT POST TIME, before the next music
post is made — that call is how the log earns real entries; no
entry is ever written for a past post after the fact. A `log`
call that omits the shelf still logs, stamped shelf=UNRECORDED —
never a guessed shelf.

Track identity is the normalized track title (case/punctuation
insensitive); the artist is recorded, never part of the identity —
the law is about the song the viewer hears twice running.
Registry: music-log.json beside this file (env MUSICLOG_FILE
overrides, for tests). A missing/unreadable registry answers
NOT-RUN, never a guessed PASS.
Exit: 0 = PASS / logged, 1 = FAIL / refused, 2 = NOT-RUN / usage.
"""
import json, os, re, sys

REGISTRY = os.environ.get(
    "MUSICLOG_FILE",
    os.path.join(os.path.dirname(os.path.abspath(__file__)),
                 "music-log.json"))


def normalize(track):
    return re.sub(r"[^a-z0-9]+", " ", track.lower()).strip()


def load_registry():
    if not os.path.isfile(REGISTRY):
        return None
    with open(REGISTRY, encoding="utf-8") as handle:
        return json.load(handle)


def save_registry(data):
    with open(REGISTRY, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=1)


def last_entry(data):
    entries = data.get("entries", [])
    return entries[-1] if entries else None


def repeats_last(data, track):
    previous = last_entry(data)
    if previous is None:
        return None
    if normalize(previous.get("track", "")) == normalize(track):
        return previous
    return None


def main(argv):
    if not argv:
        print("NOT-RUN: usage — check|log|last (see docstring)")
        return 2
    data = load_registry()
    if data is None:
        print("NOT-RUN: music-log.json missing or unreadable")
        return 2
    command = argv[0]
    if command == "last":
        previous = last_entry(data)
        if previous is None:
            print("EMPTY — no tracks logged yet")
            return 0
        print(json.dumps(previous))
        return 0
    if command == "check" and len(argv) == 2:
        clash = repeats_last(data, argv[1])
        if clash:
            print(f"FAIL — '{argv[1]}' was the track on the previous "
                  f"video ({clash.get('video_id')}, {clash.get('date')}); "
                  "never the same song twice in a row")
            return 1
        print(f"PASS — '{argv[1]}' does not repeat the last track")
        return 0
    if command == "log" and len(argv) in (6, 7):
        day, video_id, track, artist, fit = argv[1:6]
        shelf = argv[6] if len(argv) == 7 else "UNRECORDED"
        clash = repeats_last(data, track)
        if clash:
            print(f"REFUSED — '{track}' repeats the previous video's "
                  "track; the rotation is law, the log will not "
                  "record a break of it")
            return 1
        data.setdefault("entries", []).append(
            {"date": day, "video_id": video_id, "track": track,
             "artist": artist, "fit": fit, "shelf": shelf})
        save_registry(data)
        print(f"LOGGED — {video_id}: {track} ({day}; shelf: "
              f"{shelf})")
        return 0
    print("NOT-RUN: usage — check|log|last (see docstring)")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
