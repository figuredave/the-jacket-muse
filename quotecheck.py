#!/usr/bin/env python3
"""QUOTECHECK — never the same quote twice (David's rule:
MEMORY.md socials — standing posts carry fresh material every
round; a repeated quote is a defect, not a rerun). The
Never-Twice law in its quote clothes: every quote Muse posts is
fingerprinted into this bank when it goes up, and a candidate
quote is checked against the bank before it is ever scheduled.

  quotecheck.py check "<quote>"        PASS unless banked before
  quotecheck.py check --file <path>    same, quote read from file
  quotecheck.py bank <date> <venue> "<quote>"
                                       record a posted quote —
                                       REFUSES if already banked
  quotecheck.py count                  how many quotes are banked

The fingerprint is the normalized text (lowercase, punctuation
stripped, whitespace collapsed) hashed — rewording punctuation or
spacing does not launder a repeat. Registry: quotecheck.json
beside this file (env QUOTECHECK_FILE overrides, for tests).
The bank starts empty on the night this citizen is built:
historical quotes live in the posted record, unharvested — the
bank is complete only from tonight forward, and says so.
Exit: 0 = PASS / banked, 1 = FAIL / refused, 2 = NOT-RUN / usage.
"""
import hashlib, json, os, re, sys

REGISTRY = os.environ.get(
    "QUOTECHECK_FILE",
    os.path.join(os.path.dirname(os.path.abspath(__file__)),
                 "quotecheck.json"))


def fingerprint(text):
    normalized = re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()
    return hashlib.sha1(normalized.encode("utf-8")).hexdigest()


def load_registry():
    if not os.path.isfile(REGISTRY):
        return {"quotes": {}}
    with open(REGISTRY, encoding="utf-8") as handle:
        return json.load(handle)


def save_registry(data):
    with open(REGISTRY, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=1)


def read_quote(argv):
    if argv and argv[0] == "--file":
        with open(argv[1], encoding="utf-8") as handle:
            return handle.read().strip()
    return " ".join(argv).strip()


def main(argv):
    if not argv:
        print("NOT-RUN: usage — check|bank|count (see docstring)")
        return 2
    data = load_registry()
    command = argv[0]
    if command == "count":
        print(f"{len(data.get('quotes', {}))} quotes banked")
        return 0
    if command == "check":
        try:
            quote = read_quote(argv[1:])
        except (IndexError, OSError) as problem:
            print(f"NOT-RUN: cannot read the quote: {problem}")
            return 2
        if not quote:
            print("NOT-RUN: empty quote")
            return 2
        prior = data.get("quotes", {}).get(fingerprint(quote))
        if prior:
            print(f"FAIL — this quote is already banked "
                  f"({prior.get('venue')}, {prior.get('date')}); "
                  "never the same quote twice")
            return 1
        print("PASS — quote not in the bank")
        return 0
    if command == "bank" and len(argv) >= 4:
        day, venue = argv[1], argv[2]
        quote = read_quote(argv[3:])
        mark = fingerprint(quote)
        prior = data.get("quotes", {}).get(mark)
        if prior:
            print(f"REFUSED — already banked ({prior.get('venue')}, "
                  f"{prior.get('date')}); a repeat does not enter "
                  "the bank twice")
            return 1
        data.setdefault("quotes", {})[mark] = {
            "date": day, "venue": venue, "text": quote[:120]}
        save_registry(data)
        print(f"BANKED — {venue} {day}")
        return 0
    print("NOT-RUN: usage — check|bank|count (see docstring)")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
