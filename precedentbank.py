#!/usr/bin/env python3
"""THE PRECEDENT BANK + RULINGS LEDGER + PRECEDENT PATROL (David's system,
patterns.md COMPARE-TWO + SCHEMA STORE, RATIO-AND-SCOPE AT INTAKE, and
PRECEDENT PATROL, 2026-12-25 research annexes).

Item 19 — pair+schema precedents: a precedent is banked ONLY as a
contrasting pair plus the 3-line schema {principle, conditions,
failure_signature}. Banking without a contrasting case is REFUSED:
one case alone teaches almost nothing (Gick & Holyoak retrieval finding
in the annex). BOUNDARY: this bank is the NEW format for NEW precedents.
No seed migration converts anything automatically — old prose precedents
stay where they live (magnet.py's corpus store, precedent.py's
cases.json); this bank does not touch them.

Item 20 — ratio+scope rulings (same citizen: a ruling IS a precedent
with a scope): a ruling record requires {ruling, ratio (reason +
producing case), scope}. `apply` outside the recorded scope REFUSES
unless a distinguishing-step record is supplied with the application.

Item 22 — patrol_attest mode of THIS citizen (chosen over magnet.py:
the bank is the store being searched, so the patrol lives with it):
`attest "<problem>"` searches the bank by RELATIONAL keywords (role and
relation words, not topic words), quotes hits into an attestation
record in patrol-log.jsonl, and returns its id for a brief to cite.
No hits = the attestation reads NO-PRECEDENT-FOUND — a valid, recorded
outcome, never a silent pass.

Run: precedentbank.py bank --case C --contrast K --principle P
       --conditions CD --failure F
     precedentbank.py list
     precedentbank.py ruling --ruling R --ratio RA --case C --scope S
     precedentbank.py apply --ruling ID --scope S [--distinguish D]
     precedentbank.py attest "<problem words>"
Exit: 0 done, 1 refused, 2 usage / NOT-RUN.
"""
import json
import os
import re
import sys
import uuid
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
STORE = os.environ.get("PB_STORE", os.path.join(HERE, "precedentbank.json"))
PATROL = os.environ.get("PB_PATROL", os.path.join(HERE, "patrol-log.jsonl"))
RELATIONAL = {
    "before", "after", "without", "against", "instead", "despite",
    "because", "unless", "until", "between", "over", "under", "owner",
    "approves", "refuses", "verifies", "posts", "deletes", "labels",
    "checks", "never", "always", "only", "first", "then", "same",
    "different", "outside", "inside", "real", "fake", "proven",
    "claimed", "missing", "duplicate", "silent", "warning", "rule",
}


def load_store():
    if os.path.isfile(STORE):
        with open(STORE, encoding="utf-8") as handle:
            return json.load(handle)
    return {"precedents": [], "rulings": [], "applications": []}


def save_store(data):
    with open(STORE, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=1)


def stamp_now():
    return datetime.now().isoformat(timespec="seconds")


def refuse(message):
    print("REFUSED: " + message)
    return 1


def flag_value(args, flag):
    if flag in args:
        spot = args.index(flag)
        if spot + 1 < len(args):
            return args[spot + 1]
    return None


def cmd_bank(args):
    fields = {
        "case": flag_value(args, "--case"),
        "contrasting_case": flag_value(args, "--contrast"),
        "principle": flag_value(args, "--principle"),
        "conditions": flag_value(args, "--conditions"),
        "failure_signature": flag_value(args, "--failure"),
    }
    missing = [name for name, value in fields.items() if not value]
    if missing:
        return refuse("precedent not banked — missing " +
                      ", ".join(missing) +
                      ". A precedent is a contrasting PAIR plus the "
                      "3-line schema (principle / conditions / "
                      "failure_signature); a lone case is refused, "
                      "not banked half-formed.")
    data = load_store()
    record = dict(fields)
    record["id"] = "prec-" + uuid.uuid4().hex[:8]
    record["banked_at"] = stamp_now()
    data["precedents"].append(record)
    save_store(data)
    print(f"BANKED {record['id']}: {fields['case']} VS "
          f"{fields['contrasting_case']} — {fields['principle']}")
    return 0


def cmd_ruling(args):
    fields = {
        "ruling": flag_value(args, "--ruling"),
        "ratio": flag_value(args, "--ratio"),
        "producing_case": flag_value(args, "--case"),
        "scope": flag_value(args, "--scope"),
    }
    absent = [name for name, value in fields.items() if not value]
    if absent:
        return refuse("ruling not recorded — missing " +
                      ", ".join(absent) +
                      ". Ratio-and-scope at intake: no ruling stands "
                      "without its reason, its producing case, and "
                      "its explicit scope.")
    data = load_store()
    record = dict(fields)
    record["id"] = "rule-" + uuid.uuid4().hex[:8]
    record["recorded_at"] = stamp_now()
    data["rulings"].append(record)
    save_store(data)
    print(f"RULED {record['id']}: {fields['ruling']} "
          f"[scope: {fields['scope']}]")
    return 0


def cmd_apply(args):
    ruling_id = flag_value(args, "--ruling")
    use_scope = flag_value(args, "--scope")
    distinguish = flag_value(args, "--distinguish")
    data = load_store()
    found = None
    for entry in data["rulings"]:
        if entry["id"] == ruling_id:
            found = entry
    if found is None:
        return refuse(f"no ruling {ruling_id!r} on record — an "
                      "unrecorded ruling cannot be applied at all.")
    if not use_scope:
        return refuse("application names no scope — the scope is "
                      "checked, never assumed.")
    in_scope = use_scope.strip().lower() == found["scope"].strip().lower()
    if not in_scope and not distinguish:
        return refuse(f"'{use_scope}' is outside the recorded scope "
                      f"'{found['scope']}' of {ruling_id}. Applying a "
                      "ruling outside its scope requires a "
                      "distinguishing-step record (--distinguish "
                      "\"<the material difference>\") — never an "
                      "assumption in either direction.")
    note = {"ruling": ruling_id, "applied_scope": use_scope,
            "distinguishing_step": distinguish, "at": stamp_now()}
    data["applications"].append(note)
    save_store(data)
    kind = "in-scope" if in_scope else "DISTINGUISHED out-of-scope"
    print(f"APPLIED {ruling_id} ({kind}) at scope '{use_scope}'")
    return 0


def relational_words(text):
    found_words = re.findall(r"[a-z']+", (text or "").lower())
    return [word for word in found_words if word in RELATIONAL]


def cmd_attest(args):
    problem = " ".join(args)
    if not problem:
        print(__doc__)
        return 2
    keys = relational_words(problem)
    data = load_store()
    hits = []
    for entry in data["precedents"]:
        blob = " ".join(str(entry.get(name, "")) for name in
                        ("case", "contrasting_case", "principle",
                         "conditions", "failure_signature")).lower()
        matched = [word for word in keys if word in blob]
        if matched:
            hits.append({"id": entry["id"],
                         "quote": entry["principle"],
                         "matched_relational": sorted(set(matched))})
    for entry in data["rulings"]:
        blob = (entry["ruling"] + " " + entry["ratio"]).lower()
        matched = [word for word in keys if word in blob]
        if matched:
            hits.append({"id": entry["id"], "quote": entry["ruling"],
                         "matched_relational": sorted(set(matched))})
    verdict = "HITS" if hits else "NO-PRECEDENT-FOUND"
    record = {"id": "attest-" + uuid.uuid4().hex[:8], "at": stamp_now(),
              "problem": problem, "relational_keywords": keys,
              "verdict": verdict, "hits": hits}
    with open(PATROL, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(record) + "\n")
    print(f"ATTESTATION {record['id']}: {verdict} "
          f"(relational keywords: {', '.join(keys) or 'none'})")
    for hit in hits:
        print(f"  {hit['id']}: \"{hit['quote']}\" "
              f"[matched: {', '.join(hit['matched_relational'])}]")
    if not hits:
        print("  NO-PRECEDENT-FOUND — recorded as the outcome; "
              "weigh it fresh (try -> weigh -> judge).")
    return 0


def cmd_list(args):
    data = load_store()
    print(f"precedents: {len(data['precedents'])} · "
          f"rulings: {len(data['rulings'])} · "
          f"applications: {len(data['applications'])}")
    for entry in data["precedents"]:
        print(f"  {entry['id']} {entry['case']} VS "
              f"{entry['contrasting_case']} — {entry['principle']}")
    for entry in data["rulings"]:
        print(f"  {entry['id']} {entry['ruling']} "
              f"[scope: {entry['scope']}]")
    return 0


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 2
    routes = {"bank": cmd_bank, "ruling": cmd_ruling,
              "apply": cmd_apply, "attest": cmd_attest,
              "list": cmd_list}
    handler = routes.get(args[0])
    if handler is None:
        print(__doc__)
        return 2
    return handler(args[1:])


if __name__ == "__main__":
    sys.exit(main())
