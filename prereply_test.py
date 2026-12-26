#!/usr/bin/env python3
"""Regression tests for prereply.py - the pre-reply audit + selfcheck.
All sources are FIXTURE corpora built in a temp dir, so the verdicts test
the instrument, not the live record's current contents."""
import json, os, tempfile

import prereply

PATTERNS = """# FIXTURE REGISTRY

P1 SIGN-IN = GOOGLE | PROMOTED, low stakes. Default: Continue with Google on every sign-in, never ask about a password.

P9 THUMBNAILS FIRST | Shorts text covers are the main job; side jobs never outrun covers.
"""

CODIFY = {"entries": [
    {"id": "bananas-ripening", "rule": "bananas ripen faster inside a paper bag kept in the pantry",
     "source": "fixture", "status": "words"},
]}

RIGHT = {"consequential": [
    {"id": "zebras-stripes", "phrases": ["zebra", "stripes", "herd"],
     "why": "fixture rule about zebra stripes in the herd"},
]}

MEMORY = """# FIXTURE MEMORY
- The greenhouse watering rota runs on Tuesdays and Fridays.
- Loner's tuxedo cat is named Ozzy and prefers solitude.
"""

INVENTORY = """# FIXTURE CODE INVENTORY
| widget.py | sorts the widget collection by size |
| sprocket.py | counts sprockets in the workshop bins |
"""

OWN_OUTPUT = """# FIXTURE DAY FILE
Morning work: the gate registry held 1359 videos at scan time.
The deciding fact: his first AI video was Piccolo, released 2025-11-26.
"""

def build_sources(root):
    def put(name, text):
        path = os.path.join(root, name)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        return path
    return {
        "registry": [put("patterns.md", PATTERNS)],
        "codify": put("codify.json", json.dumps(CODIFY)),
        "right": put("right.json", json.dumps(RIGHT)),
        "memory": [put("MEMORY.md", MEMORY)],
        "inventory": put("code-inventory.md", INVENTORY),
        "own_outputs": [put("2026-12-25.md", OWN_OUTPUT),
                        os.path.join(root, "patterns.md")],
    }

CASES = []

def case(name):
    def wrap(fn):
        CASES.append((name, fn))
        return fn
    return wrap

def run():
    passed = 0
    with tempfile.TemporaryDirectory() as root:
        sources = build_sources(root)

        @case("registry-answered question FAILS with citation")
        def _():
            verdict, trace = prereply.audit(
                "Should I sign in with Google or use a password?", sources)
            return (verdict.startswith("ASKING-IS-A-FAILURE")
                    and any("STEP 1" in line and "FOUND" in line for line in trace)
                    and any("patterns.md" in line for line in trace))

        @case("genuinely open question is CLEAR")
        def _():
            verdict, trace = prereply.audit(
                "What color should the boathouse door be painted?", sources)
            return verdict.startswith("CLEAR")

        @case("do-it-for-me question flagged at step 5")
        def _():
            verdict, trace = prereply.audit(
                "Can you tap the share button and copy the link on your phone?", sources)
            return (verdict.startswith("ASKING-IS-A-FAILURE")
                    and any("STEP 5" in line and "FLAGGED" in line for line in trace))

        @case("citizen-answered question FAILS at step 4")
        def _():
            verdict, trace = prereply.audit(
                "How many sprockets are in the workshop bins?", sources)
            return (verdict.startswith("ASKING-IS-A-FAILURE")
                    and any("STEP 4" in line and "sprocket.py" in line for line in trace))

        @case("selfcheck finds the planted exhibit")
        def _():
            code, lines = prereply.selfcheck(
                "When was his first AI video Piccolo released?", sources)
            text = "\n".join(lines)
            return code == 0 and "EXHIBIT-FOUND" in text and "Piccolo" in text

        @case("selfcheck with no exhibit says NOT-FOUND")
        def _():
            code, lines = prereply.selfcheck(
                "What is the airspeed of an unladen swallow?", sources)
            return code == 1 and any("NOT-FOUND" in line for line in lines)

        for name, fn in CASES:
            try:
                success = bool(fn())
                detail = ""
            except Exception as error:
                success, detail = False, f": {error}"
            print(("PASS  " if success else "FAIL  ") + name + detail)
            passed += success
    print(f"TOTAL: {passed}/{len(CASES)} passed")
    return passed == len(CASES)

if __name__ == "__main__":
    raise SystemExit(0 if run() else 1)
