#!/usr/bin/env python3
"""THE ANALOGY GATE + SCORED CONFIDENCE LEDGER + DEPTH GATE
(Words Hunt items 4 + 5, patterns.md line 73; David's ruling
2026-12-26: "Figure it out, let's go get it done").

ANALOGY GATE: a cross-domain claim is a transfer. It is stamped
METAPHOR-UNTESTED on entry and flips to MAPPED only when all four
mapping fields are on file: correspondences, relations preserved,
attributes dropped, and the causal relation that must hold
(Gentner structure mapping, patterns.md research annex).
`check` scans a text for cited transfers; a cited transfer that is
unmapped -- or absent from the registry -- is reported as carrying
the label "metaphor, untested".

CONFIDENCE LEDGER: numeric confidence is logged with its basis in
confidence.jsonl, an append-only chain in the chainlog house style
(each entry stores the hash of the entry before it). A later score
entry marks a subject hit or miss; `calibration` prints stated vs
outcome per subject. This generalises the prediction line conductor.py
logs per job into a ledger for any subject; conductor's own file is
not duplicated or touched.

DEPTH GATE: a domain counts as DEPTH only when its record carries
BOTH a production artefact reference (a real file, verified to exist)
AND an external test reference (a suite file on disk, verified to
exist). A self-rating alone reads NOT-DEPTH, with the missing half
named. Never a self-rating (Dunning-Kruger / fluency guard).

Run: analogy.py add "<claim>" --from <domain> --to <domain>
     analogy.py map <id> --correspondences "..." --relations "..."
         --dropped "..." --causal "..."
     analogy.py check "<text>"
     analogy.py conf "<subject>" <0-100> --basis "..."
     analogy.py score <subject> --outcome hit|miss
     analogy.py calibration
     analogy.py depth-add <domain> [--artefact <file>]
         [--external-test <file>] [--self-rating <0-100>]
     analogy.py depth <domain>
Registries default beside this file; ANALOGY_REGISTRY,
ANALOGY_CONFIDENCE and ANALOGY_DEPTH name other files (tests).
"""
import hashlib, json, os, re, sys, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
REGISTRY_FILE = os.environ.get(
    "ANALOGY_REGISTRY", os.path.join(HERE, "analogy.json"))
CONFIDENCE_FILE = os.environ.get(
    "ANALOGY_CONFIDENCE", os.path.join(HERE, "confidence.jsonl"))
DEPTH_FILE = os.environ.get(
    "ANALOGY_DEPTH", os.path.join(HERE, "depth.json"))
GENESIS = "0" * 64
MAPPING_FIELDS = ("correspondences", "relations", "dropped", "causal")
UNTESTED_LABEL = "metaphor, untested"


def stamp_now():
    return datetime.datetime.now().isoformat(timespec="seconds")


def load_registry(path=REGISTRY_FILE):
    if not os.path.exists(path):
        return {"transfers": []}
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def save_registry(registry, path=REGISTRY_FILE):
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(registry, handle, indent=1)


def add_transfer(claim, from_domain, to_domain, source="",
                 path=REGISTRY_FILE):
    registry = load_registry(path)
    record = {"id": len(registry["transfers"]) + 1,
              "claim": claim, "from_domain": from_domain,
              "to_domain": to_domain, "source": source,
              "state": "METAPHOR-UNTESTED", "created": stamp_now()}
    for field in MAPPING_FIELDS:
        record[field] = ""
    registry["transfers"].append(record)
    save_registry(registry, path)
    return record


def find_transfer(registry, record_id):
    for record in registry["transfers"]:
        if record["id"] == record_id:
            return record
    return None


def map_transfer(record_id, fields, path=REGISTRY_FILE):
    """Fill mapping fields; flip to MAPPED only when all four hold."""
    registry = load_registry(path)
    record = find_transfer(registry, record_id)
    if record is None:
        return None
    for field in MAPPING_FIELDS:
        if fields.get(field):
            record[field] = fields[field]
    complete = all(record[field] for field in MAPPING_FIELDS)
    record["state"] = "MAPPED" if complete else "METAPHOR-UNTESTED"
    save_registry(registry, path)
    return record


def cited_transfers(text, registry):
    """Transfers a text cites: a registered pair named by its domains
    or its claim, plus arrow citations (source -> target) whether or
    not the registry knows them."""
    lowered = text.lower()
    found = []
    known_pairs = set()
    for record in registry["transfers"]:
        pair = (record["from_domain"].lower(),
                record["to_domain"].lower())
        named = (pair[0] in lowered and pair[1] in lowered)
        if named or record["claim"].lower() in lowered:
            found.append(record)
            known_pairs.add(pair)
    arrow = re.compile(r"([A-Za-z][\w .'-]*?)\s*(?:->|→)\s*"
                       r"([A-Za-z][\w .'-]*)")
    for match in arrow.finditer(text):
        pair = (match.group(1).strip().lower(),
                match.group(2).strip().lower())
        already = any(pair[0].endswith(known[0])
                      and pair[1].startswith(known[1])
                      for known in known_pairs)
        if pair not in known_pairs and not already:
            found.append({"id": None, "claim": match.group(0).strip(),
                          "from_domain": match.group(1).strip(),
                          "to_domain": match.group(2).strip(),
                          "state": "ABSENT"})
            known_pairs.add(pair)
    return found


def check_text(text, path=REGISTRY_FILE):
    registry = load_registry(path)
    lines = []
    for record in cited_transfers(text, registry):
        route = f"{record['from_domain']} -> {record['to_domain']}"
        if record["state"] == "MAPPED":
            lines.append(f"MAPPED: {route} — mapping on file")
        elif record["state"] == "ABSENT":
            lines.append(f"UNTESTED: {route} — not in the registry; "
                         f"label: {UNTESTED_LABEL}")
        else:
            lines.append(f"UNTESTED: {route} — transfer "
                         f"#{record['id']} is unmapped; "
                         f"label: {UNTESTED_LABEL}")
    return lines


def entry_hash(previous, sequence, stamp, entry):
    material = json.dumps(entry, sort_keys=True)
    joined = f"{previous}|{sequence}|{stamp}|{material}"
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()


def read_confidence(path=CONFIDENCE_FILE):
    records = []
    if not os.path.exists(path):
        return records
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                records.append(json.loads(line))
    return records


def append_confidence(entry, path=CONFIDENCE_FILE):
    records = read_confidence(path)
    previous = records[-1]["hash"] if records else GENESIS
    sequence = len(records) + 1
    stamp = stamp_now()
    record = {"seq": sequence, "at": stamp, "prev": previous,
              "entry": entry,
              "hash": entry_hash(previous, sequence, stamp, entry)}
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(record) + "\n")
    return record


def log_confidence(subject, value, basis, path=CONFIDENCE_FILE):
    if not 0 <= value <= 100:
        return None
    entry = {"kind": "confidence", "subject": subject,
             "value": value, "basis": basis}
    return append_confidence(entry, path)


def log_score(subject, outcome, path=CONFIDENCE_FILE):
    if outcome not in ("hit", "miss"):
        return None
    entry = {"kind": "score", "subject": subject, "outcome": outcome}
    return append_confidence(entry, path)


def calibration(path=CONFIDENCE_FILE):
    """Per subject: mean stated confidence, hit rate, and the gap
    (mean stated minus hit rate, in points; positive = overconfident).
    A subject with no scores reports its hit rate as unscored."""
    subjects = {}
    for record in read_confidence(path):
        entry = record["entry"]
        bucket = subjects.setdefault(
            entry["subject"], {"values": [], "hits": 0, "misses": 0})
        if entry["kind"] == "confidence":
            bucket["values"].append(entry["value"])
        elif entry.get("outcome") == "hit":
            bucket["hits"] += 1
        else:
            bucket["misses"] += 1
    report = {}
    for subject, bucket in subjects.items():
        values = bucket["values"]
        mean_stated = sum(values) / len(values) if values else None
        scored = bucket["hits"] + bucket["misses"]
        hit_rate = bucket["hits"] / scored if scored else None
        gap = None
        if mean_stated is not None and hit_rate is not None:
            gap = round(mean_stated - hit_rate * 100, 1)
        report[subject] = {"mean_stated": mean_stated,
                           "scored": scored, "hits": bucket["hits"],
                           "hit_rate": hit_rate, "gap": gap}
    return report


def calibration_lines(path=CONFIDENCE_FILE):
    lines = []
    for subject, stats in sorted(calibration(path).items()):
        if stats["hit_rate"] is None:
            lines.append(f"{subject}: stated "
                         f"{stats['mean_stated']} — unscored")
        else:
            lines.append(f"{subject}: stated {stats['mean_stated']} "
                         f"vs hit rate {round(stats['hit_rate'] * 100, 1)} "
                         f"({stats['hits']}/{stats['scored']}) — "
                         f"gap {stats['gap']:+} points")
    return lines or ["no confidence entries on file"]


def load_depth(path=DEPTH_FILE):
    if not os.path.exists(path):
        return {"domains": {}}
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def register_depth(domain, artefact="", external_test="",
                   self_rating=None, path=DEPTH_FILE):
    registry = load_depth(path)
    record = {"artefact": artefact, "external_test": external_test,
              "self_rating": self_rating}
    registry["domains"][domain] = record
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(registry, handle, indent=1)
    return record


def resolve_reference(reference):
    if os.path.isabs(reference):
        return reference
    return os.path.join(HERE, reference)


def depth_verdict(domain, path=DEPTH_FILE):
    """(is_depth, message). DEPTH needs both halves verified on disk;
    anything less names the missing half. Self-rating never counts."""
    registry = load_depth(path)
    record = registry["domains"].get(domain)
    if record is None:
        return False, (f"NOT-DEPTH: {domain} — no depth record on file; "
                       "missing: production artefact, external test")
    missing = []
    artefact = record.get("artefact") or ""
    if not artefact:
        missing.append("production artefact (none on file)")
    elif not os.path.isfile(resolve_reference(artefact)):
        missing.append(f"production artefact (file does not exist: "
                       f"{artefact})")
    external_test = record.get("external_test") or ""
    if not external_test:
        missing.append("external test (none on file)")
    elif not os.path.isfile(resolve_reference(external_test)):
        missing.append(f"external test (file does not exist: "
                       f"{external_test})")
    if missing:
        note = ""
        if record.get("self_rating") is not None:
            note = "; a self-rating alone is not depth"
        return False, (f"NOT-DEPTH: {domain} — missing: "
                       + "; ".join(missing) + note)
    return True, (f"DEPTH: {domain} — artefact {artefact} and "
                  f"external test {external_test} both verified on disk")


def option_value(arguments, flag):
    if flag in arguments:
        position = arguments.index(flag)
        if position + 1 < len(arguments):
            return arguments[position + 1]
    return ""


def main():
    arguments = sys.argv[1:]
    if not arguments:
        print(__doc__)
        return 2
    command = arguments[0]
    if command == "add" and len(arguments) >= 2:
        record = add_transfer(
            arguments[1], option_value(arguments, "--from"),
            option_value(arguments, "--to"),
            source=option_value(arguments, "--source"))
        print(f"ADDED transfer #{record['id']}: "
              f"{record['from_domain']} -> {record['to_domain']} — "
              f"METAPHOR-UNTESTED (label: {UNTESTED_LABEL})")
        return 0
    if command == "map" and len(arguments) >= 2:
        fields = {field: option_value(arguments, "--" + field)
                  for field in MAPPING_FIELDS}
        record = map_transfer(int(arguments[1]), fields)
        if record is None:
            print(f"NOT-RUN: no transfer #{arguments[1]}")
            return 2
        print(f"transfer #{record['id']}: {record['state']}")
        return 0
    if command == "check" and len(arguments) >= 2:
        lines = check_text(" ".join(arguments[1:]))
        for line in lines:
            print(line)
        if not lines:
            print("no cited transfers found in the text")
        return 1 if any("UNTESTED" in line for line in lines) else 0
    if command == "conf" and len(arguments) >= 3:
        record = log_confidence(arguments[1], int(arguments[2]),
                                option_value(arguments, "--basis"))
        if record is None:
            print("NOT-RUN: confidence must be 0-100")
            return 2
        print(f"LOGGED confidence seq {record['seq']}: "
              f"{arguments[1]} = {arguments[2]}")
        return 0
    if command == "score" and len(arguments) >= 2:
        record = log_score(arguments[1],
                           option_value(arguments, "--outcome"))
        if record is None:
            print("NOT-RUN: outcome must be hit or miss")
            return 2
        print(f"SCORED seq {record['seq']}: {arguments[1]} "
              f"{option_value(arguments, '--outcome')}")
        return 0
    if command == "calibration":
        for line in calibration_lines():
            print(line)
        return 0
    if command == "depth-add" and len(arguments) >= 2:
        rating = option_value(arguments, "--self-rating")
        register_depth(arguments[1],
                       artefact=option_value(arguments, "--artefact"),
                       external_test=option_value(arguments,
                                                  "--external-test"),
                       self_rating=int(rating) if rating else None)
        print(f"depth record saved for {arguments[1]}")
        return 0
    if command == "depth" and len(arguments) >= 2:
        is_depth, message = depth_verdict(arguments[1])
        print(message)
        return 0 if is_depth else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
