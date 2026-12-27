#!/usr/bin/env python3
"""THE SPEECH ENGINE (NEW, 2026-12-26) — reverse-engineers David's garble.

Takes the Ear corpus (ear-corpus.jsonl) as data: pairs of what the
speech-to-text wrote (as_transcribed) and what David meant (meant),
each carrying the corpus's own error_class. The engine derives the
transformation grammar from the TRAIN split only — lexicons and a
similarity threshold fitted on train — then predicts the class of
each FROZEN-TEST pair without ever reading its label first, and
reports held-out performance exactly as measured.

The frozen split is never used in derivation. A class with no train
instance is underivable and the engine says so instead of inventing
a rule for it after the fact.

Verbs: derive | validate | report (report = derive + validate,
prints a compact summary and writes speechengine-findings.json).
--- NOTES ---
WHAT: The Speech Engine — derives the transformation grammar of one speaker's speech-to-text garble from the Ear corpus train split, and reports held-out performance exactly as measured.
HOW IT HELPS: A new garble is read against a fitted grammar instead of guessed at, and a class with no train instance is named underivable instead of being invented after the fact.
WHAT IT IS FOR: The language model's engine room — the piece that learns how the wearer's speech actually arrives, so the rest of the line can read it.
--- END NOTES ---
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CORPUS = os.path.join(HERE, "ear-corpus.jsonl")
DECODER = os.path.join(HERE, "decoder.json")
FINDINGS = os.path.join(HERE, "speechengine-findings.json")

VOWELS = set("aeiouy")


def fold(w):
    """Crude phonetic fold: lowercase, digraphs collapsed, c/q normalized."""
    w = w.lower()
    w = w.replace("ph", "f").replace("ck", "k").replace("qu", "kw")
    w = re.sub(r"c(?=[aou])", "k", w)
    w = w.replace("c", "s").replace("q", "k")
    return w


def lev(a, b):
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def sim(a, b):
    a, b = fold(a), fold(b)
    if not a or not b:
        return 0.0
    return 1.0 - lev(a, b) / max(len(a), len(b))


def differing(garble, meant):
    """Tokens that differ between garble and meant (shared tokens removed)."""
    g = garble.lower().split()
    m = meant.lower().split()
    gd = [t for t in g if t not in m]
    md = [t for t in m if t not in g]
    return gd, md


def load_pairs(path=CORPUS):
    pairs = []
    for line in open(path):
        line = line.strip()
        if not line:
            continue
        r = json.loads(line)
        if r.get("as_transcribed") and r.get("meant"):
            pairs.append({
                "id": r.get("id"),
                "split": r.get("split"),
                "garble": r["as_transcribed"],
                "meant": r["meant"],
                "cls": r.get("error_class"),
            })
    return pairs


def derive(train):
    """Fit lexicons + threshold on TRAIN only. Returns the grammar."""
    name_targets, func_pairs, domain_words = set(), {}, set()
    for p in train:
        gd, md = differing(p["garble"], p["meant"])
        if p["cls"] == "sound-alike-name-rendering":
            name_targets.update(md)
        elif p["cls"] == "function-word-homophone-swap":
            for a, b in zip(gd, md):
                func_pairs[a] = b
        elif p["cls"] == "domain-neighbor-substitution":
            domain_words.update(gd + md)
    # Threshold: grid-search the value that best separates train's
    # domain-neighbor pairs (low sim) from its sound-alike pairs (high sim).
    best_t, best_fit = 0.5, -1
    for t10 in range(30, 95, 5):
        t = t10 / 100.0
        fit = 0
        for p in train:
            gd, md = differing(p["garble"], p["meant"])
            if not gd or not md:
                continue
            s = sim(gd[0], md[0])
            if p["cls"] == "domain-neighbor-substitution" and s < t:
                fit += 1
            if p["cls"] in ("technical-word-sound-alike",
                            "sound-alike-name-rendering",
                            "function-word-homophone-swap") and s >= t:
                fit += 1
        if fit > best_fit:
            best_t, best_fit = t, fit
    return {"name_targets": sorted(name_targets), "func_pairs": func_pairs,
            "domain_words": sorted(domain_words), "threshold": best_t}


def predict(grammar, garble, meant):
    """The derived decision list. Returns (predicted_class, rule_fired)."""
    g = garble.strip()
    gd, md = differing(garble, meant)
    if g.startswith("("):
        return "fragmentary-render", "R1-parenthetical"
    if "read as" in g or re.search(r"\b\w/\w\b", g):
        return "character-shape-confusion", "R2-shape-note"
    if "spelled out" in g:
        return "indicator-event", "R3-spelled-out"
    if len(g.split()) >= 8:
        # A whole utterance standing where a word/phrase belongs is not a
        # garble pair at all — it is David explaining the mechanism itself.
        return "indicator-event", "R3b-whole-utterance"
    if any(t in grammar["name_targets"] for t in md):
        return "sound-alike-name-rendering", "R4-name-target"
    if any(t in grammar["func_pairs"] for t in gd):
        return "function-word-homophone-swap", "R5-function-pair"
    if gd and md:
        s = sim(gd[0], md[0])
        if s < grammar["threshold"] and (
                gd[0] in grammar["domain_words"] or md[0] in grammar["domain_words"]):
            return "domain-neighbor-substitution", "R6-domain-low-sim"
        raw_caps = any(t[:1].isupper() and t.lower() in gd for t in garble.split())
        if len(gd) == 1 and raw_caps and len(md[0]) <= len(gd[0]):
            # A proper-noun-shaped token collapsing to a shorter common word.
            # NOTE: this rule rests on a single train instance (Baden -> bad).
            return "unfamiliar-word-reshaping", "R7-capitalized-collapse"
    return "technical-word-sound-alike", "R8-phonetic-residue"


def validate(grammar, frozen):
    rows, leaked = [], 0
    train_keys = set()
    results = {"correct": 0, "total": 0, "misses": []}
    for p in frozen:
        pred, rule = predict(grammar, p["garble"], p["meant"])
        ok = pred == p["cls"]
        results["total"] += 1
        results["correct"] += ok
        rows.append({"id": p["id"], "garble": p["garble"], "meant": p["meant"],
                     "actual": p["cls"], "predicted": pred, "rule": rule, "ok": ok})
        if not ok:
            results["misses"].append(rows[-1])
    return results, rows


def report():
    pairs = load_pairs()
    train = [p for p in pairs if p["split"] == "train"]
    frozen = [p for p in pairs if p["split"] != "train"]
    grammar = derive(train)
    # train fit of the decision list itself
    fit = sum(1 for p in train
              if predict(grammar, p["garble"], p["meant"])[0] == p["cls"])
    res, rows = validate(grammar, frozen)
    # leakage: a frozen pair identical to a train pair is not a fair test
    train_pairs = {(p["garble"], p["meant"]) for p in train}
    leaked = [r for r in rows if (r["garble"], r["meant"]) in train_pairs]
    fair = [r for r in rows if (r["garble"], r["meant"]) not in train_pairs]
    fair_correct = sum(1 for r in fair if r["ok"])
    # classes present in frozen but absent from train = underivable
    train_classes = {p["cls"] for p in train}
    underivable = sorted({p["cls"] for p in frozen} - train_classes)
    # garbles mapping to >1 class across the whole corpus (context decides)
    by_garble = {}
    for p in pairs:
        by_garble.setdefault(p["garble"].lower(), set()).add(p["cls"])
    ambiguous = {g: sorted(cs) for g, cs in by_garble.items() if len(cs) > 1}
    # coverage of the decoder's live substitution table, if readable
    coverage = None
    if os.path.exists(DECODER):
        try:
            dec = json.load(open(DECODER))
            subs = dec.get("substitutions") or []
            live = [s for s in subs if isinstance(s, dict)
                    and s.get("status") == "live" and s.get("garble") and s.get("reading")]
            if live:
                covered = sum(1 for s in live
                              if predict(grammar, s["garble"], s["reading"])[1]
                              != "R8-phonetic-residue")
                residue = sum(1 for s in live
                              if predict(grammar, s["garble"], s["reading"])[1]
                              == "R8-phonetic-residue")
                coverage = {"live_substitutions": len(live),
                            "classed_by_derived_grammar": covered,
                            "phonetic_residue": residue}
        except Exception:
            coverage = None
    out = {
        "engine": "speechengine",
        "corpus": {"train_pairs": len(train), "frozen_pairs": len(frozen)},
        "grammar": grammar,
        "train_fit": f"{fit}/{len(train)}",
        "heldout": {"correct": res["correct"], "total": res["total"],
                    "accuracy": round(res["correct"] / max(res["total"], 1), 3),
                    "leaked_items": [r["id"] for r in leaked],
                    "fair_items": len(fair), "fair_correct": fair_correct,
                    "fair_accuracy": round(fair_correct / max(len(fair), 1), 3),
                    "misses": res["misses"]},
        "underivable_classes": underivable,
        "ambiguous_garbles": ambiguous,
        "decoder_coverage": coverage,
    }
    with open(FINDINGS, "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1))
    return out


def main():
    verb = sys.argv[1] if len(sys.argv) > 1 else "report"
    if verb in ("derive", "validate", "report"):
        report()
    else:
        print("NOT-RUN: usage — derive | validate | report")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
