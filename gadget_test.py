#!/usr/bin/env python3
"""Tests for gadget.py — PROJECT INSPECTOR GADGET judged on fixture
registries: kind detection per shape, a finding surfaced with its
owner named, an unrunnable probe reported NOT-RUN (never skipped in
silence), and an unknown thing refused in words. Fixtures only — the
real registries are never touched here.
"""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import gadget

failures = []
total = [0]


def check(label, condition, detail=""):
    total[0] += 1
    if condition:
        print(f"PASS: {label}")
    else:
        print(f"FAIL: {label} — {detail}")
        failures.append(label)


MINI_PROGRAM = '''#!/usr/bin/env python3
"""A miniature program."""


def greet(name):
    return "hello " + name


if __name__ == "__main__":
    print(greet("world"))
'''

PASSING_SUITE = '''#!/usr/bin/env python3
import sys
print("miniature suite: 1/1 passed")
sys.exit(0)
'''

FAILING_SUITE = '''#!/usr/bin/env python3
import sys
print("miniature suite: 0/1 passed")
sys.exit(1)
'''

FAKE_READABILITY = '''#!/usr/bin/env python3
import sys
print("CLEAN " + sys.argv[-1])
'''

FAKE_RIDER = '''#!/usr/bin/env python3
import sys
if sys.argv[-1] == "mini.py":
    print("THE RIDER on mini.py:")
    print("  STAKE: a fixture stake")
else:
    print(sys.argv[-1] + " carries NO RIDER")
'''

FAKE_GATE = '''#!/usr/bin/env python3
import json, os, sys
state = json.load(open(os.path.join(os.path.dirname(
    os.path.abspath(__file__)), "gate.json")))
record = state["videos"][sys.argv[2]]
status = "verified_real"
if record["desc_check"] == "ai_marked":
    status = "ai_out"
print(json.dumps({"id": sys.argv[2], "status": status,
                  "desc_check": record["desc_check"],
                  "studio_ai": record["studio_ai"], "missing": []}))
'''

FAKE_UPDATER = '''#!/usr/bin/env python3
print("the-jacket-muse: v9.9 (hub on record)")
print("mini.py: IN SYNC")
'''

GOOD_VIDEO = "Xy9Zz8Yy7Xx"
BAD_VIDEO = "Ab1Cd2Ef3Gh"
POST_ID = "123456789012345"


def write(path, text):
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def write_json(path, data):
    write(path, json.dumps(data))


def build_home(with_rider=True):
    home = tempfile.mkdtemp(prefix="gadget-home-")
    write(os.path.join(home, "mini.py"), MINI_PROGRAM)
    write(os.path.join(home, "mini_test.py"), PASSING_SUITE)
    write(os.path.join(home, "broken.py"), MINI_PROGRAM)
    write(os.path.join(home, "broken_test.py"), FAILING_SUITE)
    write(os.path.join(home, "readability.py"), FAKE_READABILITY)
    write(os.path.join(home, "gate.py"), FAKE_GATE)
    write(os.path.join(home, "updater.py"), FAKE_UPDATER)
    if with_rider:
        write(os.path.join(home, "rider.py"), FAKE_RIDER)
    write_json(os.path.join(home, "spine.json"), {
        "organs": [{"program": "mini.py", "vertebra": "readings"}],
        "floating": [], "vertebrae": [], "rule": "fixture"})
    write_json(os.path.join(home, "adapter.json"), {
        "boundaries": [{"id": "mini-boundary", "program": "mini.py"}]})
    write_json(os.path.join(home, "titans.json"), [])
    write_json(os.path.join(home, "trustledger.json"), {
        "streams": {"mini-patrol": {"streak": 3, "best": 5}}})
    write_json(os.path.join(home, "gate.json"), {
        "videos": {
            GOOD_VIDEO: {"name": "Good", "desc_check": "clean",
                         "studio_ai": "No", "quotes_title": "yes",
                         "quotes_cover": "yes",
                         "posted": [{"venue": "youtube",
                                     "date": "2026-12-25",
                                     "url": "https://youtu.be/x"}]},
            BAD_VIDEO: {"name": "Bad", "desc_check": "clean",
                        "studio_ai": "No", "quotes_title": None,
                        "quotes_cover": None,
                        "posted": [{"venue": "nowhere",
                                    "date": "2026-12-25",
                                    "url": "https://example.com/x"}]}},
        "venues": {"youtube": {"rules_read": "2026-12-22"}}})
    write_json(os.path.join(home, "versions.json"), [
        {"artifact": "some-video", "version": "v1", "venue": "youtube",
         "status": "live", "evidence": "carries " + GOOD_VIDEO},
        {"artifact": "the-jacket-muse", "version": "v9.9",
         "venue": "github", "status": "live",
         "evidence": "fixture release"}])
    write(os.path.join(home, "neverlost.jsonl"),
          json.dumps({"entry": "the loss of " + BAD_VIDEO}) + "\n")
    write_json(os.path.join(home, "vaults.json"), {
        "rule": "fixture", "removed": [], "vaults": [
            {"platform": "facebook", "holds": "posts", "seed": [
                "A fixture post - " + POST_ID + " (2026-12-25)"],
             "full_index": []}]})
    return home


def build_kit():
    kit = tempfile.mkdtemp(prefix="gadget-kit-")
    with zipfile.ZipFile(os.path.join(kit, "the-jacket.zip"),
                         "w") as archive:
        archive.writestr("mini.py", MINI_PROGRAM)
    shots = os.path.join(kit, "proof-shots")
    os.makedirs(shots)
    write(os.path.join(shots, "release-the-jacket-muse-v9.9.png"),
          "fixture")
    return kit


def inspect(thing, home, kit):
    stream = io.StringIO()
    with contextlib.redirect_stdout(stream):
        code = gadget.inspect_thing(thing, home, kit, REGISTRY)
    return code, stream.getvalue()


REGISTRY = gadget.load_json(os.path.join(HERE, "gadget.json"))


def main():
    home = build_home()
    kit = build_kit()
    try:
        kind, _ = gadget.detect_kind("mini.py", home, kit)
        check("program detected by shape", kind == "program", kind)
        kind, _ = gadget.detect_kind(GOOD_VIDEO, home, kit)
        check("video detected from the gate registry",
              kind == "video", kind)
        kind, _ = gadget.detect_kind("v9.9", home, kit)
        check("release detected by tag", kind == "release", kind)
        kind, _ = gadget.detect_kind(POST_ID, home, kit)
        check("post detected from the vault", kind == "post", kind)

        code, sheet = inspect("mini.py", home, kit)
        check("a sound program reads SOUND", code == 0
              and "VERDICT: SOUND" in sheet, sheet)
        check("the sheet shows probes with references",
              "[spine] ok" in sheet and "readings" in sheet, sheet)

        code, sheet = inspect("broken.py", home, kit)
        check("a failing suite surfaces as a finding",
              code == 1 and "VERDICT: FINDINGS (3)" in sheet
              and "[suite] FINDING" in sheet
              and "worst: suite" in sheet, sheet)
        check("the finding names its owner",
              "owner: the program's own crew" in sheet, sheet)

        code, sheet = inspect(GOOD_VIDEO, home, kit)
        check("a clean video reads SOUND", code == 0
              and "VERDICT: SOUND" in sheet, sheet)

        code, sheet = inspect(BAD_VIDEO, home, kit)
        check("a bad video's findings surface together",
              code == 1 and "[venues] FINDING" in sheet
              and "[neverlost] FINDING" in sheet
              and "[quotes] FINDING" in sheet, sheet)

        code, sheet = inspect("v9.9", home, kit)
        check("a release reads SOUND", code == 0
              and "VERDICT: SOUND" in sheet
              and "zip integrity clean" in sheet, sheet)

        code, sheet = inspect(POST_ID, home, kit)
        check("a post shows its seal and its gaps",
              "[seal] ok" in sheet and "[gate-link] NOT-RUN" in sheet
              and "[breadcrumb] FINDING" in sheet, sheet)

        code, sheet = inspect("total-nonsense-zzz", home, kit)
        check("an unknown thing is refused in words",
              code == 2 and "REFUSED" in sheet, sheet)
    finally:
        shutil.rmtree(home, ignore_errors=True)
        shutil.rmtree(kit, ignore_errors=True)

    bare_home = build_home(with_rider=False)
    kit = build_kit()
    try:
        code, sheet = inspect("mini.py", bare_home, kit)
        check("an unrunnable probe is NOT-RUN, never silent",
              code == 2 and "VERDICT: NOT-RUN" in sheet
              and "[rider] NOT-RUN" in sheet, sheet)
    finally:
        shutil.rmtree(bare_home, ignore_errors=True)
        shutil.rmtree(kit, ignore_errors=True)

    print(f"\ngadget_test: {total[0] - len(failures)}/{total[0]} "
          f"checks passed, {len(failures)} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
