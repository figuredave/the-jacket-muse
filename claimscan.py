#!/usr/bin/env python3
"""CLAIMSCAN - scans OUTGOING text before it posts, for the failure classes
that reached the public on 2026-12-24:
  1. BANNED CLAIMS BY MEANING (mistakes #5/#13): the false 'no-code' claim
     was drafted by Muse, copied from a draft to four surfaces, and defended
     by spelling distinctions. The writer stands INSIDE the gate
     (handover-strategy-claim-truth-2026-12-24.md): outgoing text is scanned
     against claimscan.json's banned list, normalized so spelling, hyphens
     and punctuation cannot hide a claim.
  2. FROZEN COUNTS (mistake #6): a stale round number ('800+ videos') rode
     in copy for weeks. Any explicit '<number> videos|shorts|uploads' claim
     is compared against the LIVE gate.json registry total at scan time;
     a number that is not the registry number is flagged, with both numbers.
  3. FACEBOOK FORMAT (Firing #1): with --venue facebook, >5 hashtags or a
     link in the post text is flagged (Meta's own format, researched
     2026-12-18: max 5 hashtags, no links in post text).
  4. AI DISCLOSURE (Firing #6): with --ai, the FIRST line must carry the
     disclosure (a disclosure that exists only in chat does not exist).
  5. SELF CLAIMS (--self, David's ruling 2026-12-25 13:27, patterns.md
     "THE CLAIM GATE APPLIES TO MUSE'S OWN SENTENCES"): the gate turns
     inward - Muse's own draft sentences TO DAVID are scanned for
     comparative/superlative/assertion claims that carry no evidence base
     in the same sentence. The NO FLATTERY rule: a positive claim names
     its evidence in the same breath, or carries the word "unverified";
     anything else reads as an unverified claim stated as fact. This is a
     FLAGGER, not a judge: every finding names the marker word it fired
     on, so a false flag is visible at a glance (the heuristic-verdict
     risk that left --self unbuilt in the 2026-12-25 annex is answered by
     naming the marker, never by guessing a verdict silently).
Usage:
  claimscan.py <text-file> [--venue facebook] [--ai] [--self]
  claimscan.py - [--venue facebook] [--ai] [--self]     (reads stdin)
Exit 0 = CLEAN, 1 = findings (each printed, named). No findings are guessed:
a check that cannot run (missing gate.json etc.) is reported as UNCHECKED.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
BANNED = os.path.join(HERE, 'claimscan.json')
GATE = os.path.join(HERE, 'gate.json')

def normalize(text):
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()

# --self marker sets (claim gate on Muse's own sentences, 2026-12-25 13:27)
SELF_CLAIM_WORDS = [
    "best", "greatest", "finest", "fastest", "slowest", "biggest",
    "smallest", "smartest", "strongest", "weakest", "easiest", "hardest",
    "most efficient", "most effective", "most reliable", "most powerful",
    "amazing", "incredible", "perfect", "flawless", "unmatched",
    "unparalleled", "world-class", "world class", "unprecedented",
    "never before", "first ever", "better than", "faster than",
    "more than any", "always works", "never fails", "guaranteed",
    "certainly", "definitely", "undoubtedly",
]
SELF_EVIDENCE = re.compile(
    r"\d|%|\bper\b|according to|based on|measured|verified|record|"
    r"\.md\b|\.py\b|\bline \d|tests?\b|of \d|count|registry|citation|"
    r"source:", re.I)

def scan_self(text):
    """Flag Muse's own claim sentences with no evidence base in them."""
    findings = []
    sentences = re.split(r"(?<=[.!?])\s+|\n+", text)
    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue
        if re.search(r"\bunverified\b", sentence, re.I):
            continue  # the rule's own exemption: the guess is labeled
        low = " " + re.sub(r"\s+", " ", sentence.lower()) + " "
        marker = next((word for word in SELF_CLAIM_WORDS if " " + word in low or word + " " in low.lstrip()), None)
        if marker and not SELF_EVIDENCE.search(sentence):
            findings.append(f"UNEVIDENCED CLAIM (--self): '{sentence[:120]}' - marker '{marker}' with no evidence base in the sentence (claim gate on Muse's own sentences, 2026-12-25 13:27: name the evidence in the same breath or mark it unverified)")
    return findings

def scan(text, venue=None, ai=False, self_mode=False):
    findings = []
    norm = " " + normalize(text) + " "
    # 1. banned claims by meaning
    try:
        banned = json.load(open(BANNED))["banned_claims"]
        for claim in banned:
            if " " + claim["phrase"] + " " in norm:
                findings.append(f"BANNED CLAIM: '{claim['phrase']}' - {claim['means']}")
    except Exception as e:
        findings.append(f"UNCHECKED banned claims (list unreadable: {e})")
    # 2. frozen counts vs the live registry
    try:
        total = len(json.load(open(GATE))["videos"])
        for match in re.finditer(r"(\d[\d,]*)\s*\+?\s*(videos|shorts|uploads)\b", text, re.I):
            claimed = int(match.group(1).replace(",", ""))
            if claimed != total:
                findings.append(f"FROZEN COUNT: text says {claimed} {match.group(2)}, gate registry holds {total} at scan time - pull the count from gate.json at writing time")
    except Exception as e:
        findings.append(f"UNCHECKED counts (gate.json unreadable: {e})")
    # 3. facebook format
    if venue == "facebook":
        tags = re.findall(r"#\w+", text)
        if len(tags) > 5:
            findings.append(f"FACEBOOK FORMAT: {len(tags)} hashtags - max 5 (Meta guidance, 2026-12-18)")
        if re.search(r"https?://|www\.", text):
            findings.append("FACEBOOK FORMAT: link in post text - no links in Facebook post text")
    # 4. AI disclosure on top
    if ai:
        first = next((line for line in text.splitlines() if line.strip()), "")
        if not (re.search(r"disclos", first, re.I) or
                re.search(r"\bAI\b.*(generated|created|made|narration|voice|animated)", first, re.I)):
            findings.append("AI DISCLOSURE: --ai set but the first line carries no disclosure - label + disclosure line go on top, at posting time")
    # 5. claim gate on Muse's own sentences
    if self_mode:
        findings.extend(scan_self(text))
    return findings

def main():
    args = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
    venue = "facebook" if "--venue" in sys.argv and "facebook" in sys.argv else None
    ai_flag = "--ai" in sys.argv
    self_flag = "--self" in sys.argv
    if not args:
        print(__doc__); return
    text = sys.stdin.read() if args[0] == "-" else open(args[0]).read()
    findings = scan(text, venue, ai_flag, self_flag)
    if findings:
        for finding in findings: print("CLAIMSCAN FAIL:", finding)
        sys.exit(1)
    print("CLAIMSCAN CLEAN")

if __name__ == "__main__":
    main()
