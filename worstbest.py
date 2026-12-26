#!/usr/bin/env python3
"""PREPARE FOR THE WORST, EXPECT THE BEST — David's order,
2026-12-25 23:51: "Write a code for prepare for the worst but
expect the best."

The stance, as code: every undertaking in this system is planned
in TWO BOOKS at once. The Worst Book holds everything that can go
wrong, each entry carrying a preparation that is already standing.
The Best Book holds everything that can go right, each entry
carrying the capture step that collects the success when it lands
— an uncaptured best is survived, not gained. A plan with an
unprepared worst or an uncaptured best is INCOMPLETE, and this
tool says so in those words; the gaps are the output.

HERITAGE (Google First — the design cites what the research found,
coding-tactics report §4 and §6, 2026-12-25):
- The PREMORTEM (Klein, HBR 2007; Mitchell, Russo & Pennington
  1989 — imagining an outcome as already occurred raised correct
  identification of failure reasons by ~30%): the Worst Book is a
  premortem, but stocked from the RECORD — the diary's firing
  classes, neverlost's losses, the Medic's escalation classes,
  virus signatures, beat skips — never invented from anxiety.
- REVERSE STRESS TESTING (Basel/PRA/EBA): start from the
  unacceptable outcome and search backwards for the scenario set
  that produces it, judged by plausibility against history. A
  worst case earns its place by precedent; one with no precedent
  is allowed but marked IMAGINED — imagination is data, mislabeled
  imagination is not.
- A best case with no capture step is a WISH, and Wishful
  Thinking's shapes apply to it by name (wishful.py: ABSENT
  evidence — the hope is the only witness).

THE LIBRARIES (worstbest.json, beside this file): worst cases and
best cases, each with its domains, its precedent (or IMAGINED),
and its preparation / capture step. A preparation is checked
against reality before it counts — it names a verification (a
file that must exist, a supply registered in hurricane.json, a
ledger state, a text on record) and the check must pass. An
unverified preparation is NO preparation, and the plan says
PHANTOM where it stood.

Verbs:
  plan <undertaking>   assemble both books for a standing
                       undertaking (hub-release, posting-run,
                       studio-pass, cooper-resync) and verdict:
                       READY, or INCOMPLETE with every missing
                       preparation and capture step named
  event <words...>     reality landed: match it against both
                       books — PLANNED WORST (was the preparation
                       standing?), PLANNED BEST (capture step
                       standing?), or UNBOOKED (neither book saw
                       it: the event is written to the chained
                       worstbest-log.jsonl and proposes its own
                       library entry, precedent = itself)
  books                print the libraries as they stand

Exit codes: plan 0 = READY, 1 = INCOMPLETE; event 0 = booked,
1 = UNBOOKED; 2 = NOT-RUN (registry unreadable, usage).
Home override for tests: WORSTBEST_HOME. In a bare folder with no
worstbest.json this answers NOT-RUN — the books describe THIS
body's record, and a stranger's folder has none on record.
"""
import json
import os
import sys
import zipfile
from datetime import datetime
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.environ.get("WORSTBEST_HOME", HERE)
REGISTRY_PATH = os.path.join(HOME, "worstbest.json")
LOG_PATH = os.path.join(HOME, "worstbest-log.jsonl")
STOPWORDS = {"the", "a", "an", "and", "or", "of", "to", "in", "on",
             "is", "it", "its", "with", "for", "that", "this", "when",
             "from", "into", "over", "under", "again", "once"}
USAGE = "NOT-RUN: usage — plan <undertaking> | event <words...> | books (see docstring)"


def now_stamp():
    try:
        zone = ZoneInfo("America/New_York")
        return datetime.now(zone).isoformat(timespec="seconds")
    except Exception:
        return datetime.now().isoformat(timespec="seconds")


def resolve(path):
    if os.path.isabs(path):
        return path
    return os.path.join(HOME, path)


def load_registry():
    if not os.path.exists(REGISTRY_PATH):
        return None
    try:
        with open(REGISTRY_PATH, encoding="utf-8") as handle:
            return json.load(handle)
    except (json.JSONDecodeError, OSError):
        return None


def load_registry_or_report():
    registry = load_registry()
    if registry is None:
        print(f"NOT-RUN: no readable worstbest.json at {REGISTRY_PATH}")
    return registry


def save_registry(registry):
    with open(REGISTRY_PATH, "w", encoding="utf-8") as handle:
        json.dump(registry, handle, indent=1, sort_keys=True)
        handle.write("\n")


# ---------- verification: a preparation counts only if it checks out ----------

def verify_file(spec):
    return True, "file stands at " + spec["path"]


def verify_text(spec):
    with open(resolve(spec["path"]), encoding="utf-8",
              errors="replace") as handle:
        found = spec["needle"] in handle.read()
    return found, f"text '{spec['needle']}' in {spec['path']}"


def verify_json_key(spec):
    try:
        data = json.load(open(resolve(spec["path"]), encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return False, spec["path"] + " is not readable JSON"
    node = data
    for part in spec["key"].split("."):
        if not isinstance(node, dict) or part not in node:
            return False, f"key {spec['key']} absent in {spec['path']}"
        node = node[part]
    return True, f"key {spec['key']} present in {spec['path']}"


def verify_zip_ok(spec):
    try:
        with zipfile.ZipFile(resolve(spec["path"])) as archive:
            bad = archive.testzip()
            count = len(archive.namelist())
    except (zipfile.BadZipFile, OSError):
        return False, spec["path"] + " is not a readable zip"
    if bad is not None:
        return False, f"zip corrupt at entry {bad}"
    return count > 0, f"zip sound, {count} entries"


def verify_ledger_single_live(spec):
    records = json.load(open(resolve(spec["path"]), encoding="utf-8"))
    newest = {}
    for record in records:
        if record.get("artifact") == spec["artifact"] \
                and record.get("venue") == spec["venue"]:
            newest[record["version"]] = record.get("status")
    live = {version for version, status in newest.items()
            if status == "live"}
    label = f"{spec['artifact']} on {spec['venue']}"
    if len(live) == 1:
        return True, f"exactly one live {label}: {sorted(live)[0]}"
    return False, f"{len(live)} live versions of {label}: {sorted(live)}"


def verify_asset_supply(spec):
    cache = json.load(open(resolve(spec["path"]), encoding="utf-8"))
    for asset in cache.get("assets", []):
        if asset.get("name") == spec["asset"]:
            return supply_verdict(spec, asset)
    return False, f"asset {spec['asset']} not in the supply cache"


def supply_verdict(spec, asset):
    backup = asset.get("backup") or {}
    location = backup.get("location")
    if not location:
        return False, f"asset {spec['asset']} has no backup"
    if not os.path.exists(resolve(location)):
        return False, f"backup for {spec['asset']} missing at {location}"
    return True, f"supply stands: {spec['asset']} backed up at {location}"


VERIFIERS = {"file": verify_file, "text": verify_text,
             "json_key": verify_json_key, "zip_ok": verify_zip_ok,
             "ledger_single_live": verify_ledger_single_live,
             "asset_supply": verify_asset_supply}


def check_step(step):
    """A preparation / capture step, judged. Returns (state, detail):
    MISSING (no step at all), PHANTOM (a step whose verification is
    absent or fails — an unverified preparation is NO preparation),
    or STANDING (verification passes, detail names the evidence)."""
    if not step:
        return "MISSING", "no step on record"
    spec = step.get("verify")
    if not spec:
        return "PHANTOM", "step carries no verification"
    if spec.get("path") and not os.path.exists(resolve(spec["path"])):
        return "PHANTOM", "no file at " + spec["path"]
    verifier = VERIFIERS.get(spec.get("kind"))
    if verifier is None:
        return "PHANTOM", f"unknown verification kind {spec.get('kind')}"
    try:
        passed, detail = verifier(spec)
    except (KeyError, TypeError, ValueError) as problem:
        return "PHANTOM", f"verification unreadable — {problem}"
    return ("STANDING", detail) if passed else ("PHANTOM", detail)


# ---------- the books ----------

def cases_for(registry, list_name, undertaking):
    domains = set(undertaking["domains"])
    return [case for case in registry.get(list_name, [])
            if domains & set(case.get("domains", []))]


def precedent_label(case):
    if case.get("precedent"):
        return "precedent: " + case["precedent"]
    return "IMAGINED — no precedent on record; kept, and labeled"


def judge_worst(case):
    if case.get("accepted"):
        if case.get("precedent"):
            return "ACCEPTED", "accepted with precedent on record"
        return "UNPREPARED", "accepted but carries no precedent — an acceptance without history is a hope"
    state, detail = check_step(case.get("preparation"))
    if state == "STANDING":
        return "PREPARED", detail
    return ("UNPREPARED", detail) if state == "MISSING" else ("PHANTOM", detail)


def judge_best(case):
    state, detail = check_step(case.get("capture"))
    if state == "STANDING":
        return "CAPTURABLE", detail
    if state == "MISSING":
        return "WISH", "no capture step — a wish (wishful shape: ABSENT; the hope is the only witness)"
    return "UNCAPTURED", detail


def show_case(case, verdict, detail, step_key):
    print(f"  [{verdict}] {case['title']}")
    print(f"      {precedent_label(case)}")
    step = case.get(step_key)
    if step:
        print(f"      {step_key}: {step['text']}")
    print(f"      check: {detail}")


def run_plan(arguments):
    if not arguments:
        print("NOT-RUN: plan needs an undertaking name")
        return 2
    registry = load_registry_or_report()
    if registry is None:
        return 2
    name = arguments[0]
    undertaking = None
    for candidate in registry.get("undertakings", []):
        if candidate["name"] == name:
            undertaking = candidate
    if undertaking is None:
        known = ", ".join(item["name"] for item in registry.get("undertakings", []))
        print(f"NOT-RUN: no undertaking '{name}' on record — standing: {known}")
        return 2
    gaps = []
    print(f"PLAN — {undertaking['title']}")
    print("THE WORST BOOK")
    for case in cases_for(registry, "worst_cases", undertaking):
        verdict, detail = judge_worst(case)
        show_case(case, verdict, detail, "preparation")
        if verdict not in ("PREPARED", "ACCEPTED"):
            gaps.append(f"worst '{case['id']}': {verdict} — {detail}")
    print("THE BEST BOOK")
    for case in cases_for(registry, "best_cases", undertaking):
        verdict, detail = judge_best(case)
        show_case(case, verdict, detail, "capture")
        if verdict != "CAPTURABLE":
            gaps.append(f"best '{case['id']}': {verdict} — {detail}")
    if gaps:
        print("VERDICT: INCOMPLETE — the missing preparations and capture steps:")
        for gap in gaps:
            print("  - " + gap)
        return 1
    print("VERDICT: READY — every worst prepared or accepted with precedent, every best capturable")
    return 0


# ---------- events: reality lands ----------

def load_chainlog():
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "chainlog", os.path.join(HERE, "chainlog.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    except Exception:
        return None


def append_log(entry):
    chainlog = load_chainlog()
    if chainlog is not None:
        chainlog.append_entry(LOG_PATH, json.dumps(entry, sort_keys=True))
        return "chained"
    with open(LOG_PATH, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, sort_keys=True) + "\n")
    return "plain append (chainlog not found beside worstbest.py)"


def tokens(text):
    words = set()
    for raw in text.lower().replace("-", " ").split():
        word = raw.strip(".,:;!?\"'()[]")
        if len(word) >= 3 and word not in STOPWORDS:
            words.add(word)
    return words


def match_case(cases, event_words):
    best_case, best_score = None, 0
    for case in cases:
        score = len(event_words & tokens(case["title"] + " " + case["id"]))
        if score > best_score:
            best_case, best_score = case, score
    return best_case if best_score >= 2 else None


def slugify(text):
    keep = [ch if ch.isalnum() else "-" for ch in text.lower()]
    slug = "".join(keep).strip("-")
    while "--" in slug:
        slug = slug.replace("--", "-")
    return slug[:48] or "unbooked-event"


def report_booked(entry, headline, case, verdict, detail, step_word):
    how = append_log(entry)
    print(headline + f": '{case['id']}'")
    print(f"  {step_word} standing at last check: {verdict} — {detail}")
    print(f"  logged ({how}): {LOG_PATH}")
    return 0


def run_event(arguments):
    if not arguments:
        print("NOT-RUN: event needs the words of what happened")
        return 2
    registry = load_registry_or_report()
    if registry is None: return 2
    text = " ".join(arguments)
    words = tokens(text)
    worst = match_case(registry.get("worst_cases", []), words)
    if worst is not None:
        verdict, detail = judge_worst(worst)
        entry = {"at": now_stamp(), "event": text, "kind": "planned-worst",
                 "case": worst["id"], "preparation_state": verdict}
        return report_booked(entry, "PLANNED WORST — the books saw this coming",
                             worst, verdict, detail, "preparation")
    best = match_case(registry.get("best_cases", []), words)
    if best is not None:
        verdict, detail = judge_best(best)
        entry = {"at": now_stamp(), "event": text, "kind": "planned-best",
                 "case": best["id"], "capture_state": verdict}
        return report_booked(entry, "PLANNED BEST — the books were expecting this",
                             best, verdict, detail, "capture step")
    proposal = {"id": slugify(text), "title": text,
                "precedent": "itself — unbooked event, " + now_stamp(),
                "domains": [], "proposed_by": "worstbest event"}
    registry.setdefault("proposals", []).append(proposal)
    save_registry(registry)
    entry = {"at": now_stamp(), "event": text, "kind": "unbooked",
             "proposal": proposal["id"]}
    how = append_log(entry)
    print("UNBOOKED — neither book saw this coming. The most valuable outcome:")
    print(f"  the event is logged ({how}) and proposes its own library entry,")
    print(f"  precedent = itself: '{proposal['id']}' now stands in the registry's")
    print("  proposals, waiting for a preparation (worst) or a capture step (best).")
    return 1


def run_books():
    registry = load_registry_or_report()
    if registry is None: return 2
    for undertaking in registry.get("undertakings", []):
        print(f"undertaking: {undertaking['name']} — {undertaking['title']}")
    print(f"worst cases: {len(registry.get('worst_cases', []))} · "
          f"best cases: {len(registry.get('best_cases', []))} · "
          f"proposals: {len(registry.get('proposals', []))}")
    return 0


def main():
    if len(sys.argv) < 2:
        print(USAGE)
        return 2
    command = sys.argv[1]
    if command == "plan":
        return run_plan(sys.argv[2:])
    if command == "event":
        return run_event(sys.argv[2:])
    if command == "books":
        return run_books()
    print(USAGE)
    return 2


if __name__ == "__main__":
    sys.exit(main())
