#!/usr/bin/env python3
"""COVERREG — the finished-cover registry, enforced (David's
law: post-board FINISHED MEANS RECORDED, 2026-12-24 — when a
thumbnail is finished and saved, its look is on record: video
ID, perceptual hash, color pairing, file. Every maker checks
the registry BEFORE building: no video gets two covers, no
pairing repeats, no two covers collide. Building without
checking the registry is how heads bump). Image similarity is
already patrolled by echo_covers/thumbcheck; what had no
citizen was the BOOK this law describes. This is the book:

  coverreg.py check <video_id> "<color pairing>"
        PASS unless the video already has a cover on record or
        the pairing is already used by another video
  coverreg.py add <video_id> <hash> "<pairing>" <file> <date>
        record a finished cover — REFUSES a second cover for
        one video and a repeated pairing
  coverreg.py list        every recorded cover

A pairing is the two line colors, order-free ('cyan/pink' is
'pink/cyan'), case-insensitive — the law bans reusing another
video's combo, in either order. Registry: coverreg.json beside
this file (env COVERREG_FILE overrides, for tests). The registry
starts empty the night this citizen is built: covers finished
before tonight live in the Owl's judge records, unharvested —
the book is complete only from tonight forward, and says so.
Exit: 0 = PASS / recorded, 1 = FAIL / refused, 2 = NOT-RUN.
"""
import json, os, sys

REGISTRY = os.environ.get(
    "COVERREG_FILE",
    os.path.join(os.path.dirname(os.path.abspath(__file__)),
                 "coverreg.json"))


def normalize_pairing(pairing):
    parts = [part.strip().lower()
             for part in pairing.replace("+", "/").split("/")]
    return "/".join(sorted(part for part in parts if part))


def load_registry():
    if not os.path.isfile(REGISTRY):
        return {"covers": {}}
    with open(REGISTRY, encoding="utf-8") as handle:
        return json.load(handle)


def save_registry(data):
    with open(REGISTRY, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=1)


def pairing_owner(data, pairing):
    wanted = normalize_pairing(pairing)
    for video_id, record in data.get("covers", {}).items():
        if normalize_pairing(record.get("pairing", "")) == wanted:
            return video_id
    return None


def main(argv):
    if not argv:
        print("NOT-RUN: usage — check|add|list (see docstring)")
        return 2
    data = load_registry()
    covers = data.get("covers", {})
    command = argv[0]
    if command == "list":
        print(f"{len(covers)} finished covers on record")
        for video_id, record in sorted(covers.items()):
            print(f"  {video_id}: {record.get('pairing')} "
                  f"({record.get('date')}) {record.get('file')}")
        return 0
    if command == "check" and len(argv) == 3:
        video_id, pairing = argv[1], argv[2]
        problems = []
        if video_id in covers:
            problems.append(f"{video_id} already has a cover on "
                            "record — one video, one cover")
        owner = pairing_owner(data, pairing)
        if owner and owner != video_id:
            problems.append(f"pairing '{pairing}' already used by "
                            f"{owner} — combos never repeat")
        if problems:
            for problem in problems:
                print(f"FAIL — {problem}")
            return 1
        print(f"PASS — {video_id} may build with '{pairing}'")
        return 0
    if command == "add" and len(argv) == 6:
        video_id, cover_hash, pairing, path, day = argv[1:6]
        if video_id in covers:
            print(f"REFUSED — {video_id} already has a cover on "
                  "record; a second cover does not enter the book")
            return 1
        owner = pairing_owner(data, pairing)
        if owner:
            print(f"REFUSED — pairing '{pairing}' already used "
                  f"by {owner}")
            return 1
        covers[video_id] = {"hash": cover_hash, "pairing": pairing,
                            "file": path, "date": day}
        save_registry(data)
        print(f"RECORDED — {video_id}: {pairing} ({day})")
        return 0
    print("NOT-RUN: usage — check|add|list (see docstring)")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
