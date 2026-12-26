#!/usr/bin/env python3
"""DONECHECK — the done signal, enforced (David's ruling,
2026-12-20: Done = quotes on the title AND the cover. Title
quotes alone are name style, NOT treated. Skip only when BOTH
carry the quoted hook word). gate.json has recorded quotes_title
and quotes_cover per video since the gate was built, but nothing
scanned the pair — a half-quoted video passed silently and 'done'
rested on the treatment flow remembering to look. This citizen
is the look:

  donecheck.py scan        every video in the gate, classified:
                           DONE (both quoted), HALF (exactly one —
                           the failure this checker exists for),
                           UNTOUCHED (neither, or unrecorded)
  donecheck.py check <id>  one video's state, by exit code

Exit: scan 0 = no HALF videos, 1 = HALF videos found (each
printed), 2 = NOT-RUN. check: 0 = DONE, 1 = HALF or UNTOUCHED
(state printed), 2 = NOT-RUN / unknown id.
Registry: gate.json beside this file (env GATE_FILE overrides).
"""
import json, os, sys

REGISTRY = os.environ.get(
    "GATE_FILE",
    os.path.join(os.path.dirname(os.path.abspath(__file__)),
                 "gate.json"))


def load_gate():
    if not os.path.isfile(REGISTRY):
        return None
    with open(REGISTRY, encoding="utf-8") as handle:
        return json.load(handle)


def classify(video):
    title = video.get("quotes_title")
    cover = video.get("quotes_cover")
    quoted = [value for value in (title, cover) if value == "yes"]
    if len(quoted) == 2:
        return "DONE"
    if len(quoted) == 1:
        return "HALF"
    return "UNTOUCHED"


def main(argv):
    gate = load_gate()
    if gate is None:
        print("NOT-RUN: gate.json missing or unreadable")
        return 2
    videos = gate.get("videos", {})
    if not argv or argv[0] == "scan":
        counts = {"DONE": 0, "HALF": 0, "UNTOUCHED": 0}
        halves = []
        for video_id, video in videos.items():
            state = classify(video)
            counts[state] += 1
            if state == "HALF":
                halves.append((video_id, video.get("name", "?")))
        print(f"DONE {counts['DONE']} · HALF {counts['HALF']} · "
              f"UNTOUCHED {counts['UNTOUCHED']} "
              f"(of {len(videos)} in the gate)")
        for video_id, name in halves:
            print(f"  HALF: {video_id} ({name}) — quotes on one "
                  "surface only; not done, not skippable")
        return 1 if halves else 0
    if argv[0] == "check" and len(argv) == 2:
        video = videos.get(argv[1])
        if video is None:
            print(f"NOT-RUN: {argv[1]} not in the gate")
            return 2
        state = classify(video)
        print(f"{argv[1]} ({video.get('name', '?')}): {state}")
        return 0 if state == "DONE" else 1
    print("NOT-RUN: usage — scan|check <id>")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
