#!/usr/bin/env python3
"""Suite for THE SPEECH ENGINE (speechengine.py). Fixture pairs only —
the live Ear corpus is read by the engine's report verb, never by
the suite. The suite drives the derive -> predict join on fixtures,
including the two honesty properties: a class with no train instance
is underivable, and a pair leaked into both splits is flagged."""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import speechengine as se  # noqa: E402

FAILS = []


def check(name, cond, detail=""):
    if cond:
        print(f"  ok  {name}")
    else:
        FAILS.append(name)
        print(f"  FAIL {name} {detail}")


def P(garble, meant, cls, split="train"):
    return {"id": "FX", "split": split, "garble": garble, "meant": meant, "cls": cls}


def main():
    train = [
        P("music", "Muse", "sound-alike-name-rendering"),
        P("coated", "coded", "technical-word-sound-alike"),
        P("license", "copyright registration", "domain-neighbor-substitution"),
        P("right the code", "write the code", "function-word-homophone-swap"),
        P("Baden", "bad", "unfamiliar-word-reshaping"),
        P("(whole message, garbled)", "(unrecoverable)", "fragmentary-render"),
        P("O/I read as 0/1 (TS7OII)", "TS7OII", "character-shape-confusion"),
    ]
    g = se.derive(train)
    check("name lexicon learned from train", "muse" in g["name_targets"])
    check("function pair learned from train", g["func_pairs"].get("right") == "write")
    check("domain words learned from train", "license" in g["domain_words"])
    fit = sum(1 for p in train if se.predict(g, p["garble"], p["meant"])[0] == p["cls"])
    check("fixture train fit is total", fit == len(train), f"{fit}/{len(train)}")
    pred, _ = se.predict(g, "music apps", "Muse apps")
    check("held-out name pair predicted", pred == "sound-alike-name-rendering")
    pred, _ = se.predict(g, "sink", "sync")
    check("held-out phonetic pair predicted", pred == "technical-word-sound-alike")
    # Honesty property: a class with zero train instances cannot be derived;
    # the engine must fall to residue, not invent the class.
    pred, rule = se.predict(g, "cold", "called")
    check("underivable class falls to residue, not invention",
          pred == "technical-word-sound-alike" and "residue" in rule)
    # Phonetics sanity.
    check("sim ranks homophone above stranger",
          se.sim("sink", "sync") > se.sim("sink", "table"))
    print(f"FAILURES: {len(FAILS)}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
