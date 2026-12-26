#!/usr/bin/env python3
"""THE KEEPER (David, 2026-12-25 23:26) — the completeness sweeper.
The ledgers claim to keep everything; the Keeper PROVES it, going back
through the originals. "Make sure Ledger keeps everything — go back if
you have to — and screenshot — make sure you fix if there's any errors,
missed work — work, work, work."

WHAT IT DOES (one pass, `keeper.py sweep`):
  SWEEP   — for each ledger (versions, gate, trust, neverlost, grants,
            and the chained logs), extract what the ORIGINALS say it
            should contain (day files, patrol logs, medic log, the
            diary). An event in the originals but not in the ledger is
            DROPPED, named with both references.
  RECOVER — a dropped item is drafted from the original record (never
            from a summary) into keeper-recovery.json. Recovery is
            APPLIED only to bookkeeping classes (versions records,
            trust events, losses, grants), through the citizen that
            owns the ledger. GATE READINGS ARE NEVER BACKFILLED FROM
            PROSE: a missing gate reading is flagged
            UNRECOVERABLE-BY-PROSE — readings come from the source
            (YouTube Studio) or not at all.
  PROVE   — web-state claims (a release live on GitHub) are checked
            for screenshot evidence in proof-shots/. A claim standing
            on text alone is PROOF-THIN. Where the claim's own record
            carries its URL, the Keeper captures the missing shot
            through the standing shots route; it never constructs a
            URL the record does not carry.
  QUEUE   — contradictions, stale records and missed work land in
            keeper-fixes.md by class: APPLIED (the Keeper fixed it
            through its citizen), CREW, DAVID, NOTE, and
            UNRECOVERABLE-BY-PROSE.
  TACTIC  — the Tactic Rule binds the Keeper itself: a check that
            fails changes tactic (structured parse, then line scan),
            never repeats blindly; both attempts are reported.

The Keeper reads originals only. Summaries are never evidence.
Run: keeper.py sweep [--propose-only] [--no-capture]
Exit: 0 = sweep completed (findings are data, not failure),
      1 = drops or errors found, 2 = NOT-RUN (a home source missing).
"""
import glob
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.expanduser("~")
CHAINED_LOGS = ["neverlost.jsonl", "nervous.jsonl", "pot-log.jsonl",
                "redeem-log.jsonl", "right-log.jsonl"]
PATROL_STREAMS = {"DP": ("dog-patrol", "dog-patrol-log.md"),
                  "RP": ("rabbit-patrol", "rabbit-patrol-log.md"),
                  "EP": ("eagle-patrol", "eagle-patrol-log.md")}
RELEASE_URL = re.compile(
    r"github\.com/figuredave/([a-z0-9-]+)/releases/tag/(v[0-9.]+)")
PATROL_ID = re.compile(r"\b([A-Z]P-2026-\d{3})\b")
BUILT_LINE = re.compile(r"\bBUILT\b|\bbuilt\b")
PROGRAM_NAME = re.compile(r"\b([a-z][a-z0-9_]*)\.py\b")


def default_config():
    return {
        "sandbox": HERE,
        "home": HOME,
        "day_glob": os.path.join(HOME, "memory", "2026-12-*.md"),
        "diary": os.path.join(HOME, "workspace", "exit-handover.md"),
        "proof_shots": os.path.join(
            HOME, "workspace", "your_files", "the-jacket", "proof-shots"),
        "kit": os.path.join(HOME, "workspace", "your_files", "the-jacket"),
        "shots_python": os.path.join(HERE, "shots-venv", "bin", "python"),
    }


def read_text(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def read_json(path, fallback):
    """Structured parse first; on failure the caller changes tactic."""
    try:
        return json.loads(read_text(path)), "parsed"
    except (OSError, json.JSONDecodeError):
        return fallback, "unreadable"


def originals_text(config):
    """Every original the sweep reads, as (reference, text) pairs."""
    sources = []
    for path in sorted(glob.glob(config["day_glob"])):
        sources.append((f"memory/{os.path.basename(path)}",
                        read_text(path)))
    if os.path.exists(config["diary"]):
        sources.append(("workspace/exit-handover.md",
                        read_text(config["diary"])))
    return sources


def resolve_reference(config, reference):
    """A recorded reference like 'memory/2026-12-24.md:773' -> a path.
    A reference may carry prose after the path ('MEMORY.md:61 — the
    frozen license position'); the first token is the path."""
    token = reference.split()[0] if reference.split() else ""
    target = re.sub(r":\d+$", "", token).strip("`'\"")
    if os.path.isabs(target):
        return target
    if target.startswith(("memory/", "workspace/", "dreams/")):
        return os.path.join(config["home"], target)
    home_copy = os.path.join(config["home"], target)
    if os.path.exists(home_copy):
        return home_copy
    return os.path.join(config["sandbox"], target)


class Findings:
    def __init__(self):
        self.checked = 0
        self.kept = 0
        self.dropped = []
        self.recovered = []
        self.proof_thin = []
        self.fixes = []
        self.tactics = []

    def fix(self, kind, text, reference):
        self.fixes.append({"class": kind, "item": text,
                           "reference": reference})

    def drop(self, ledger, item, happened_ref, missing_ref):
        self.dropped.append({
            "ledger": ledger, "item": item,
            "happened": happened_ref, "missing_from": missing_ref})


def check_chains(config, findings):
    """Every chained log must verify link by link (chainlog's own code)."""
    sys.path.insert(0, config["sandbox"])
    try:
        import chainlog
    except ImportError:
        findings.tactics.append("chains: chainlog not importable — "
                                "NOT-RUN for chain verification")
        return
    for name in CHAINED_LOGS:
        path = os.path.join(config["sandbox"], name)
        if not os.path.exists(path):
            continue
        findings.checked += 1
        ok, message = chainlog.verify_chain(path)
        if ok:
            findings.kept += 1
        else:
            findings.fix("CREW", f"chain broken in {name}: {message}",
                         f"sandbox/{name}")


def check_versions(config, findings, sources):
    path = os.path.join(config["sandbox"], "versions.json")
    records, how = read_json(path, None)
    if records is None:
        findings.tactics.append(f"versions: {how} — line scan fallback")
        records = scan_versions_fallback(path)
    if records is None:
        findings.fix("CREW", "versions.json unreadable by both tactics",
                     "sandbox/versions.json")
        return None
    findings.checked += len(records)
    findings.kept += len(records)
    flag_conflicts(records, findings)
    flag_dropped_releases(records, sources, findings)
    flag_missed_work(config, records, sources, findings)
    return records


def scan_versions_fallback(path):
    """Tactic two for a damaged registry: salvage whole JSON objects."""
    try:
        text = read_text(path)
    except OSError:
        return None
    salvaged = []
    for chunk in re.findall(r"\{[^{}]*\"artifact\"[^{}]*\}", text):
        try:
            salvaged.append(json.loads(chunk))
        except json.JSONDecodeError:
            continue
    return salvaged or None


def flag_conflicts(records, findings):
    by_key = {}
    for record in records:
        key = (record["artifact"], record["version"], record["venue"])
        by_key.setdefault(key, set()).add(record["status"])
    for key, statuses in sorted(by_key.items()):
        if len(statuses) > 1:
            findings.fix(
                "CREW",
                f"conflicting records for {key[0]} {key[1]} on "
                f"{key[2]}: statuses {sorted(statuses)} — the stale "
                "record must be corrected by its citizen",
                "sandbox/versions.json")
    live = {}
    for record in records:
        if record["status"] == "live":
            live.setdefault((record["artifact"], record["venue"]),
                            set()).add(record["version"])
    for key, versions in sorted(live.items()):
        if len(versions) > 1:
            findings.fix(
                "DAVID",
                f"double-live {key[0]} on {key[1]}: "
                f"{sorted(versions)} — one must be unlisted or "
                "superseded by ruling",
                "sandbox/versions.json")


def flag_dropped_releases(records, sources, findings):
    known = {(r["artifact"], r["version"], r["venue"]) for r in records}
    for reference, text in sources:
        for line_no, line in enumerate(text.splitlines(), 1):
            for match in RELEASE_URL.finditer(line):
                check_release_claim(match, known, reference,
                                    line_no, findings)


def propose_versions_recovery(findings, item_text, reference,
                              line_no, artifact, version, venue,
                              evidence_verb):
    findings.drop("versions", item_text,
                  f"{reference}:{line_no}", "sandbox/versions.json")
    findings.recovered.append({
        "ledger": "versions", "action": "versions-add",
        "artifact": artifact, "version": version,
        "venue": venue, "status": "live",
        "evidence": f"{evidence_verb} {reference}:{line_no} "
                    "(recovered by Keeper)",
        "reference": f"{reference}:{line_no}"})


def check_release_claim(match, known, reference, line_no, findings):
    key = (match.group(1), match.group(2), "github")
    findings.checked += 1
    if key in known:
        findings.kept += 1
        return
    propose_versions_recovery(
        findings,
        f"release {key[0]} {key[1]} live on github, "
        "no versions record",
        reference, line_no, key[0], key[1], "github",
        "release live per")


def flag_missed_work(config, records, sources, findings):
    known = {r["artifact"] for r in records}
    seen = set()
    for reference, text in sources:
        for line_no, line in enumerate(text.splitlines(), 1):
            if not BUILT_LINE.search(line):
                continue
            for name in PROGRAM_NAME.findall(line):
                check_built_program(config, name, known, seen,
                                    reference, line_no, findings)


def check_built_program(config, name, known, seen, reference,
                        line_no, findings):
    artifact = f"{name}.py"
    if artifact in known or artifact in seen:
        return
    seen.add(artifact)
    if not os.path.exists(os.path.join(config["sandbox"], artifact)):
        return
    findings.checked += 1
    propose_versions_recovery(
        findings,
        f"{artifact} built per the originals, no versions record",
        reference, line_no, artifact, "v1", "sandbox", "built per")


def trust_refs(ledger):
    refs = set()
    for stream in ledger.get("streams", {}).values():
        for event in stream.get("history", []):
            refs.add(event.get("ref", ""))
    return refs


def check_trust(config, findings):
    path = os.path.join(config["sandbox"], "trustledger.json")
    ledger, how = read_json(path, None)
    if ledger is None:
        findings.fix("CREW", f"trustledger.json {how}",
                     "sandbox/trustledger.json")
        return
    refs = trust_refs(ledger)
    for prefix, (stream, log_name) in sorted(PATROL_STREAMS.items()):
        log_path = os.path.join(config["sandbox"], log_name)
        if os.path.exists(log_path):
            check_patrol_log(prefix, stream, log_name, log_path,
                             refs, findings)


def check_patrol_log(prefix, stream, log_name, log_path, refs,
                     findings):
    seen = set()
    lines = read_text(log_path).splitlines()
    for line_no, line in enumerate(lines, 1):
        for event_id in PATROL_ID.findall(line):
            if event_id.startswith(prefix) and event_id not in seen:
                seen.add(event_id)
                check_patrol_event(stream, log_name, line, event_id,
                                   line_no, refs, findings)


def check_patrol_event(stream, log_name, line, event_id, line_no,
                       refs, findings):
    findings.checked += 1
    if any(event_id in ref for ref in refs):
        findings.kept += 1
        return
    kind = classify_patrol_line(line)
    findings.drop(
        "trustledger",
        f"{stream} event {event_id} in the patrol log, "
        "no trust record",
        f"sandbox/{log_name}:{line_no}", "sandbox/trustledger.json")
    findings.recovered.append({
        "ledger": "trustledger", "action": "trust-record",
        "stream": stream, "kind": kind,
        "evidence": f"{log_name} {event_id} — recovered by Keeper "
                    f"from sandbox/{log_name}:{line_no}",
        "reference": f"sandbox/{log_name}:{line_no}",
        "applicable": kind in ("clean", "failure")})


def classify_patrol_line(line):
    upper = line.upper()
    if "CRASH" in upper or "TRACEBACK" in upper:
        return "failure"
    if "RECONCILIATION" in upper or "BASELINE" in upper:
        return "indeterminate"
    return "clean"


def check_neverlost(config, findings):
    path = os.path.join(config["sandbox"], "neverlost.jsonl")
    if not os.path.exists(path):
        return
    for line in read_text(path).splitlines():
        if not line.strip():
            continue
        record = json.loads(line)
        entry = record.get("entry")
        if isinstance(entry, str):
            entry = json.loads(entry)
        findings.checked += 1
        reference = entry.get("reference", "")
        target = resolve_reference(config, reference)
        if os.path.exists(target):
            findings.kept += 1
        else:
            findings.fix("CREW",
                         f"neverlost entry '{entry.get('name')}' "
                         f"reference does not resolve: {reference}",
                         "sandbox/neverlost.jsonl")


def check_grants(config, findings):
    path = os.path.join(config["sandbox"], "grants.json")
    ledger, how = read_json(path, None)
    if ledger is None:
        findings.fix("CREW", f"grants.json {how}", "sandbox/grants.json")
        return
    for grant in ledger.get("grants", []):
        findings.checked += 1
        findings.kept += 1
        basis = grant.get("basis") or grant.get("reference") or ""
        if basis and not os.path.exists(
                resolve_reference(config, basis)):
            findings.fix("CREW",
                         f"grant '{grant.get('id')}' basis does not "
                         f"resolve: {basis}", "sandbox/grants.json")


def check_gate(config, findings, sources):
    path = os.path.join(config["sandbox"], "gate.json")
    gate, how = read_json(path, None)
    if gate is None:
        findings.fix("CREW", f"gate.json {how}", "sandbox/gate.json")
        return
    videos = gate.get("videos", {})
    findings.checked += len(videos)
    findings.kept += len(videos)
    gaps = [vid for vid, v in videos.items()
            if not v.get("desc_check") or not v.get("studio_ai")]
    if gaps:
        findings.fix("UNRECOVERABLE-BY-PROSE",
                     f"{len(gaps)} gate records lack a reading "
                     f"(e.g. {gaps[0]}) — readings come from Studio, "
                     "never from prose", "sandbox/gate.json")
    claims = latest_gate_claims(sources)
    actual = gate_status_counts(videos)
    for measure, claimed in claims.items():
        if claimed != actual.get(measure):
            findings.fix(
                "NOTE",
                f"gate count drift: originals claim {measure}="
                f"{claimed}, gate.json holds {actual.get(measure)} "
                "— counts evolve; the ledger at the source governs",
                "sandbox/gate.json")


def gate_status_counts(videos):
    counts = {"videos": len(videos), "verified_real": 0,
              "ai_out": 0, "provisional": 0}
    for video in videos.values():
        if video.get("studio_ai") == "Yes":
            counts["ai_out"] += 1
        elif (video.get("desc_check") == "clean"
              and video.get("studio_ai") == "No"):
            counts["verified_real"] += 1
        else:
            counts["provisional"] += 1
    return counts


def latest_gate_claims(sources):
    claims = {}
    pattern = re.compile(
        r"gate\.json (\d[\d,]*) videos \((\d+) verified_real / "
        r"(\d+) ai_out / \d+ held_blank_ai / (\d+) provisional")
    for _reference, text in sources:
        for match in pattern.finditer(text):
            claims = {"videos": int(match.group(1).replace(",", "")),
                      "verified_real": int(match.group(2)),
                      "ai_out": int(match.group(3)),
                      "provisional": int(match.group(4))}
    return claims


def check_proof(config, findings, records, capture=True):
    if not records:
        return
    shots = set()
    if os.path.isdir(config["proof_shots"]):
        shots = {name.lower() for name in os.listdir(
            config["proof_shots"])}
    manifest = []
    for record in records:
        if record["venue"] == "github":
            manifest.append(check_proof_record(
                config, findings, record, shots, capture))
    out = os.path.join(config["sandbox"], "keeper-proof.json")
    with open(out, "w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=1)


def check_proof_record(config, findings, record, shots, capture):
    findings.checked += 1
    needle = f"{record['artifact']}-{record['version']}".lower()
    shot = next((s for s in shots if needle in s), None)
    url = extract_url(record["evidence"])
    entry = {"artifact": record["artifact"],
             "version": record["version"], "url": url,
             "screenshot": shot,
             "status": "PROVEN" if shot else "PROOF-THIN"}
    if shot:
        findings.kept += 1
        return entry
    findings.proof_thin.append(entry)
    if capture and url:
        made = capture_shot(config, url, needle)
        if made:
            entry["screenshot"] = made
            entry["status"] = "PROVEN (captured by Keeper)"
            findings.kept += 1
    return entry


def extract_url(evidence):
    match = re.search(r"https?://\S+", evidence or "")
    if match:
        return match.group(0).rstrip(").,")
    match = re.search(r"github\.com/\S+", evidence or "")
    if match:
        return "https://" + match.group(0).rstrip(").,")
    return None


def capture_shot(config, url, needle):
    """The standing shots route: playwright + firefox in shots-venv."""
    python = config["shots_python"]
    if not os.path.exists(python):
        return None
    script = (
        "import sys\n"
        "from playwright.sync_api import sync_playwright\n"
        "url, out = sys.argv[1], sys.argv[2]\n"
        "with sync_playwright() as p:\n"
        "    browser = p.firefox.launch()\n"
        "    page = browser.new_page(ignore_https_errors=True)\n"
        "    page.goto(url, timeout=60000)\n"
        "    page.wait_for_timeout(2500)\n"
        "    page.screenshot(path=out)\n"
        "    browser.close()\n")
    out_path = os.path.join(config["proof_shots"],
                            f"release-{needle}.png")
    try:
        result = subprocess.run(
            [python, "-c", script, url, out_path],
            capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode == 0 and os.path.exists(out_path):
        return os.path.basename(out_path)
    return None


def apply_recoveries(config, findings, recorders):
    applied = 0
    for item in findings.recovered:
        if not item.get("applicable", True):
            item["applied"] = False
            item["why"] = ("kind indeterminate from the original — "
                           "proposed only, queued for ruling")
            label = item.get("artifact") or item.get("stream")
            findings.fix("CREW",
                         f"recovery proposed, not applied: "
                         f"{item['ledger']} {label} "
                         f"({item['reference']}) — kind indeterminate",
                         item["reference"])
            continue
        recorder = recorders.get(item["action"])
        if recorder is None:
            item["applied"] = False
            continue
        ok, message = recorder(config, item)
        item["applied"] = ok
        item["recorder"] = message
        if ok:
            applied += 1
            name = item.get("artifact") or item.get("stream")
            findings.fix("APPLIED",
                         f"{item['ledger']}: {name} recovered",
                         item["reference"])
    return applied


def run_citizen(config, script, arguments):
    command = [sys.executable,
               os.path.join(config["sandbox"], script)] + arguments
    result = subprocess.run(command, capture_output=True, text=True,
                            timeout=60)
    return result.returncode == 0, result.stdout.strip()


def versions_recorder(config, item):
    return run_citizen(config, "versions.py",
                       ["add", item["artifact"], item["version"],
                        item["venue"], item["status"], item["evidence"]])


def trust_recorder(config, item):
    return run_citizen(config, "trustledger.py",
                       ["record", item["stream"], item["kind"],
                        item["evidence"]])


def write_outputs(config, findings, applied):
    recovery_path = os.path.join(config["sandbox"],
                                 "keeper-recovery.json")
    with open(recovery_path, "w", encoding="utf-8") as handle:
        json.dump(findings.recovered, handle, indent=1)
    fixes_path = os.path.join(config["sandbox"], "keeper-fixes.md")
    lines = ["# Keeper fix queue", ""]
    for fix in findings.fixes:
        lines.append(f"- [{fix['class']}] {fix['item']} "
                     f"({fix['reference']})")
    for drop in findings.dropped:
        lines.append(f"- [DROPPED] {drop['ledger']}: {drop['item']} — "
                     f"happened at {drop['happened']}, missing from "
                     f"{drop['missing_from']}")
    for thin in findings.proof_thin:
        lines.append(f"- [PROOF-THIN] {thin['artifact']} "
                     f"{thin['version']} on github — text evidence "
                     "only, no screenshot on file")
    with open(fixes_path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    return {"checked": findings.checked, "kept": findings.kept,
            "dropped": len(findings.dropped), "recovered": applied,
            "proof_thin": len(findings.proof_thin),
            "fixes_queued": len(findings.fixes),
            "fixes_applied": applied}


def run_sweep(config=None, propose_only=False, capture=True,
              recorders=None):
    config = config or default_config()
    if recorders is None:
        recorders = {"versions-add": versions_recorder,
                     "trust-record": trust_recorder}
    findings = Findings()
    if not os.path.isdir(config["sandbox"]):
        print(f"NOT-RUN: no sandbox at {config['sandbox']}")
        return None, 2
    sources = originals_text(config)
    check_chains(config, findings)
    records = check_versions(config, findings, sources)
    check_trust(config, findings)
    check_neverlost(config, findings)
    check_grants(config, findings)
    check_gate(config, findings, sources)
    check_proof(config, findings, records, capture=capture)
    applied = 0
    if not propose_only:
        applied = apply_recoveries(config, findings, recorders)
    summary = write_outputs(config, findings, applied)
    for tactic in findings.tactics:
        print(f"TACTIC: {tactic}")
    print("KEEPER SWEEP: checked {checked} / kept {kept} / dropped "
          "{dropped} / recovered {recovered} / proof-thin "
          "{proof_thin} / fixes queued {fixes_queued} / fixes "
          "applied {fixes_applied}".format(**summary))
    for drop in findings.dropped:
        print(f"DROPPED [{drop['ledger']}] {drop['item']} — "
              f"{drop['happened']} vs {drop['missing_from']}")
    bad = findings.dropped or any(
        f["class"] in ("CREW", "DAVID", "UNRECOVERABLE-BY-PROSE")
        for f in findings.fixes)
    return summary, 1 if bad else 0


def main():
    args = sys.argv[1:]
    if not args or args[0] != "sweep":
        print("NOT-RUN: usage — keeper.py sweep [--propose-only] "
              "[--no-capture]")
        return 2
    _summary, code = run_sweep(
        propose_only="--propose-only" in args,
        capture="--no-capture" not in args)
    return code


if __name__ == "__main__":
    sys.exit(main())
