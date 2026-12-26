#!/usr/bin/env python3
"""Regression tests for claimscan.py - the 2026-12-24 public-claim failures.
Each case is a text that either DID ship and hurt, or must stay shippable."""
import claimscan

CASES = [
    # (name, text, kwargs, expect_fail_substr or None for CLEAN)
    ("zero-code title flagged",
     "I Built an AI to Run My YouTube Channel - From Zero Code to a Real Expert System",
     {}, "zero code"),
    ("no-code hyphen variant flagged",
     "A no-code system that runs my channel for me.",
     {}, "no code"),
    ("joined hashtag spelling flagged",
     "Built my channel system myself. #NoCode #AIAgent",
     {}, "nocode"),
    ("clean built-from-scratch text passes",
     "I Built an AI to Run My YouTube Channel - A Real Expert System Built From Scratch",
     {}, None),
    ("true personal history is NOT the claim",
     "I had never written code before December 2026. Then I built the system, with code.",
     {}, None),
    ("facebook 6 hashtags flagged",
     "New video up. #a #b #c #d #e #f",
     {"venue": "facebook"}, "FACEBOOK FORMAT"),
    ("facebook link flagged",
     "New video up, watch at https://youtu.be/abc",
     {"venue": "facebook"}, "FACEBOOK FORMAT"),
    ("facebook 5 hashtags clean",
     "New video up. #a #b #c #d #e",
     {"venue": "facebook"}, None),
    ("ai without disclosure flagged",
     "THE ANIMALS - the law-keepers of the sandbox city.\nFull cast, 12 minutes.",
     {"ai": True}, "AI DISCLOSURE"),
    ("ai with disclosure on top passes",
     "AI Disclosure: this video was created with AI animation and AI narration.\nTHE ANIMALS - the law-keepers.",
     {"ai": True}, None),
    # --self fixtures (claim gate on Muse's own sentences, 2026-12-25 13:27;
    # the first is the caught sentence class from patterns.md itself)
    ("self: evidence-free superlative flagged",
     "That is the most efficient teaching method I have ever been run through.",
     {"self_mode": True}, "UNEVIDENCED CLAIM"),
    ("self: bare superlative flagged",
     "This is the best system we have built.",
     {"self_mode": True}, "UNEVIDENCED CLAIM"),
    ("self: evidenced claim passes",
     "The scan ran clean: 12 of 12 tests passed, per claimscan_test.py output.",
     {"self_mode": True}, None),
    ("self: unverified-marked claim passes",
     "This may be the fastest route, unverified until the run lands.",
     {"self_mode": True}, None),
    ("self: plain factual sentence passes",
     "The registry was updated this morning and the patrol ran at noon.",
     {"self_mode": True}, None),
    ("self: mode off leaves the sentence alone",
     "This is the best system we have built.",
     {}, None),
]

def main():
    passed = 0
    for name, text, kw, expect in CASES:
        findings = claimscan.scan(text, **kw)
        if expect is None:
            success = not findings
            print(("PASS  " if success else "FAIL  ") + name + ("" if success else f": expected CLEAN, got {findings}"))
        else:
            success = any(expect in finding for finding in findings)
            print(("PASS  " if success else "FAIL  ") + name + ("" if success else f": expected finding '{expect}', got {findings}"))
        passed += success
    # frozen count: whatever the registry holds, a wrong number must flag
    import json, os
    total = len(json.load(open(os.path.join(os.path.dirname(__file__), "gate.json")))["videos"])
    findings = claimscan.scan(f"Join {total + 500} videos on the channel.")
    success = any("FROZEN COUNT" in finding for finding in findings)
    print(("PASS  " if success else "FAIL  ") + f"frozen count flagged (registry {total}, text {total + 500})")
    passed += success
    findings = claimscan.scan(f"Join {total} videos on the channel.")
    success = not findings
    print(("PASS  " if success else "FAIL  ") + f"live registry count passes ({total})")
    passed += success
    print(f"TOTAL: {passed}/{len(CASES) + 2} passed")
if __name__ == "__main__":
    main()
