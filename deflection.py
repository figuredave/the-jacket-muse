#!/usr/bin/env python3
"""DEFLECTION - the Deflection Test Reader (David's ruling, 2026-12-26:
"Figure it out, let's go get it done"; Words Hunt item 6).

Source structure: ~/workspace/sandbox/patterns.md, "THE HALF-OPEN DOOR -
the deflection test" (extracted by David's order, 2026-12-25 13:35).
The five parts, as written there:
  (1) A subject returns under a HALF-OPEN DOOR - reduced trust, explicit
      conditions, a window (~2-3 weeks in the source case).
  (2) The violation recurs on a KNOWN item - a rule already taught.
  (3) THE TEST: when corrected calmly on the fact, the subject either
      ADDRESSES THE SITUATION (the fact, the cost, the rule) = repair-type,
      or REFRAMES IT AS A RELATIONSHIP CONFLICT (me-vs-you, ego,
      grievance) = relapse-type. "The reframe is the signature."
  (4) THE TRAJECTORY RULE: the decision variable is never the single
      incident; it is the slope.
  (5) THE WINDOW: behavior inside the probation window is the verdict;
      past the window without relapse, the door opens further; relapse
      inside it closes the door.
David ordered it applied to: WORKERS (corrected crews), COOPER'S RELAYS,
PLATFORMS, and MUSE ITSELF.

This reader judges TEXT, never people. It classifies responses-to-
correction - worker reports, relays, platform replies, Muse's own
replies. A "subject" in the record is a stream / relay / report source,
never a person being judged as a person.

Classification is transparent marker matching, defined below:
  ADDRESS markers - fact / cost / rule vocabulary plus concrete fix
  statements (the text engages what was corrected and what it will do).
  REFRAME markers - grievance / ego / authority vocabulary (the text
  recasts the correction as a relationship conflict).
Every verdict prints the quoted lines that decided it. A verdict with
no quoted evidence is structurally impossible here: decide() refuses
to build one (the house rule - no verdict without its evidence lines).

Verdicts: REPAIR-TYPE (address only), RELAPSE-TYPE (reframe only),
MIXED (both present, both quoted), NOT-A-CORRECTION-RESPONSE (neither
marker set appears anywhere - the text is not answering a correction
and the test does not apply; this verdict is reachable by design and
the reader never forces the binary).

Usage:
  deflection.py read <file> [--subject NAME] [--record PATH]
      Classify the file's text, print verdict + quoted evidence, and
      append one line to the probation record (deflection.jsonl).
  deflection.py record <subject> [--record PATH]
      Print the subject's trajectory: reads inside the window (21 days,
      the top of the source case's ~2-3 weeks) and the slope per the
      trajectory rule (part 4).
Exit: 0 = read / recorded, 2 = usage or file error.
"""
import argparse, datetime, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_RECORD = os.path.join(HERE, "deflection.jsonl")
WINDOW_DAYS = 21  # patterns.md: window "~2-3 weeks in the source case"

# ADDRESS markers: fact / cost / rule vocabulary + concrete fix statements.
ADDRESS_MARKERS = [
    r"\bfact\b", r"\bcost\b", r"\brule\b", r"\bviolation\b",
    r"\berror\b", r"\bmistake\b", r"\bwrong\b", r"\bbroke\b",
    r"\bbreach\b", r"\bdamage\b", r"\bconsequence\b",
    r"\bfixed\b", r"\bfixing\b", r"\bcorrected\b", r"\brepaired\b",
    r"\bchanged\b", r"\bupdated\b", r"\breverted\b", r"\bremoved\b",
    r"\brebuilt\b", r"\bverified\b", r"\bwill fix\b", r"\bcheck\b",
    r"\bgate\b", r"\brecorded\b", r"\blogged\b", r"\bnext time\b",
    r"\bthe fix\b", r"\bi did\b", r"\bhappened\b",
]
# REFRAME markers: grievance / ego / authority vocabulary - the correction
# recast as me-vs-you, ego, grievance, or an authority claim.
REFRAME_MARKERS = [
    r"\byou always\b", r"\byou never\b", r"\bunfair\b", r"\bblame\b",
    r"\bhurt\b", r"\battacked\b", r"\bpicking on\b", r"\bagainst me\b",
    r"\bpersonal\b", r"\bego\b", r"\brespect\b", r"\btrust me\b",
    r"\bdavid said\b", r"\bnot my fault\b", r"\byou told me\b",
    r"\bgrievance\b", r"\bcomplaint\b", r"\bunappreciated\b",
    r"\bafter all i\b", r"\bwho are you to\b", r"\bin charge\b",
    r"\bthe brief was\b", r"\bthe tools failed\b", r"\btools were\b",
    r"\bmy work is\b", r"\bhow dare\b", r"\bfeud\b",
]
ADDRESS_RES = [re.compile(pat, re.IGNORECASE) for pat in ADDRESS_MARKERS]
REFRAME_RES = [re.compile(pat, re.IGNORECASE) for pat in REFRAME_MARKERS]

REPAIR = "REPAIR-TYPE"
RELAPSE = "RELAPSE-TYPE"
MIXED = "MIXED"
NOT_CORRECTION = "NOT-A-CORRECTION-RESPONSE"
RELAPSE_SCORE = {RELAPSE: 1.0, MIXED: 0.5, REPAIR: 0.0}


def hits_in_line(line, compiled):
    return any(regex.search(line) for regex in compiled)


def scan_lines(lines):
    """Return (address_evidence, reframe_evidence): the quoted lines that
    carry each marker set. A line may appear in both lists."""
    address_evidence, reframe_evidence = [], []
    for line in lines:
        text = line.strip()
        if not text:
            continue
        if hits_in_line(text, ADDRESS_RES):
            address_evidence.append(text)
        if hits_in_line(text, REFRAME_RES):
            reframe_evidence.append(text)
    return address_evidence, reframe_evidence


def decide(verdict, evidence):
    """The house rule, enforced: no verdict exists without quoted
    evidence lines that decided it."""
    if not evidence:
        raise ValueError(f"verdict {verdict} refused: no quoted evidence")
    return {"verdict": verdict, "evidence": evidence}


def classify(text):
    """Classify one response-to-correction text. Returns a decide() dict
    whose evidence quotes the deciding lines (for NOT-A-CORRECTION-
    RESPONSE, every scanned line is quoted as checked, marker-free)."""
    lines = text.splitlines()
    address_evidence, reframe_evidence = scan_lines(lines)
    if address_evidence and reframe_evidence:
        evidence = ([f"ADDRESS: {line}" for line in address_evidence]
                    + [f"REFRAME: {line}" for line in reframe_evidence])
        return decide(MIXED, evidence)
    if address_evidence:
        return decide(REPAIR, [f"ADDRESS: {line}"
                               for line in address_evidence])
    if reframe_evidence:
        return decide(RELAPSE, [f"REFRAME: {line}"
                                for line in reframe_evidence])
    scanned = [f"SCANNED, NO MARKER: {line.strip()}"
               for line in lines if line.strip()]
    if not scanned:
        scanned = ["SCANNED, NO MARKER: <empty text>"]
    return decide(NOT_CORRECTION, scanned)


def append_record(record_path, subject, result, when):
    entry = {"subject": subject, "date": when.isoformat(),
             "verdict": result["verdict"], "evidence": result["evidence"]}
    with open(record_path, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry) + "\n")
    return entry


def load_records(record_path, subject):
    if not os.path.exists(record_path):
        return []
    entries = []
    for raw in open(record_path, encoding="utf-8"):
        raw = raw.strip()
        if not raw:
            continue
        entry = json.loads(raw)
        if entry.get("subject") == subject:
            entries.append(entry)
    entries.sort(key=lambda entry: entry["date"])
    return entries


def slope_of(scored_days):
    """Least-squares slope of relapse score against days. The trajectory
    rule (part 4): the decision variable is the slope, never one read."""
    count = len(scored_days)
    if count < 2:
        return None
    mean_day = sum(day for day, _ in scored_days) / count
    mean_score = sum(score for _, score in scored_days) / count
    numerator = sum((day - mean_day) * (score - mean_score)
                    for day, score in scored_days)
    denominator = sum((day - mean_day) ** 2 for day, _ in scored_days)
    if denominator == 0:
        return 0.0
    return numerator / denominator


def trajectory(record_path, subject):
    """Reads inside the window + slope, per parts (4) and (5). The window
    anchors on the subject's newest read: the probation clock runs from
    the latest behavior on record."""
    entries = load_records(record_path, subject)
    if not entries:
        return [f"NO RECORD: {subject} has no reads in the probation record"]
    newest = datetime.date.fromisoformat(entries[-1]["date"])
    window_start = newest - datetime.timedelta(days=WINDOW_DAYS)
    inside = [entry for entry in entries
              if datetime.date.fromisoformat(entry["date"]) >= window_start]
    report = [f"TRAJECTORY: {subject}",
              f"window: {window_start.isoformat()} .. "
              f"{newest.isoformat()} ({WINDOW_DAYS} days, patterns.md "
              f"~2-3 weeks)"]
    report.append(f"reads inside window: {len(inside)} "
                  f"(of {len(entries)} on record)")
    for entry in inside:
        report.append(f"  {entry['date']}  {entry['verdict']}")
    scored = []
    for entry in inside:
        if entry["verdict"] in RELAPSE_SCORE:
            day = (datetime.date.fromisoformat(entry["date"])
                   - window_start).days
            scored.append((day, RELAPSE_SCORE[entry["verdict"]]))
    slope = slope_of(scored)
    if slope is None:
        report.append("slope: INSUFFICIENT - fewer than two applicable "
                      "reads inside the window")
        return report
    if slope > 0.01:
        direction = "RISING - relapse compounding (trajectory rule, part 4)"
    elif slope < -0.01:
        direction = "FALLING - repair compounding"
    else:
        direction = "FLAT - no slope inside the window"
    report.append(f"slope: {slope:+.3f} relapse-score/day - {direction}")
    relapses = sum(1 for entry in inside if entry["verdict"] == RELAPSE)
    if relapses:
        report.append("window verdict (part 5): relapse inside the "
                      "window - the door closes")
    elif len(scored) == len(inside) and scored:
        report.append("window verdict (part 5): no relapse inside the "
                      "window - the door opens further")
    else:
        report.append("window verdict (part 5): no full relapse inside "
                      "the window; slope above is the standing reading")
    return report


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    read_parser = commands.add_parser("read")
    read_parser.add_argument("file")
    read_parser.add_argument("--subject", default="unspecified")
    read_parser.add_argument("--record", default=DEFAULT_RECORD)
    record_parser = commands.add_parser("record")
    record_parser.add_argument("subject")
    record_parser.add_argument("--record", default=DEFAULT_RECORD)
    args = parser.parse_args()
    if args.command == "record":
        for line in trajectory(args.record, args.subject):
            print(line)
        return 0
    if not os.path.exists(args.file):
        print(f"UNREAD: no such file: {args.file}")
        return 2
    text = open(args.file, encoding="utf-8").read()
    result = classify(text)
    entry = append_record(args.record, args.subject, result,
                          datetime.date.today())
    print(f"VERDICT: {result['verdict']}  (subject: {args.subject}, "
          f"date: {entry['date']})")
    print("evidence (the lines that decided it):")
    for line in result["evidence"]:
        print(f"  \"{line}\"")
    print(f"recorded: {args.record}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
