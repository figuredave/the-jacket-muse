#!/usr/bin/env python3
"""THE CHAPTER (David, 2026-12-25) — the closing protocol. A chapter of
the work (a day, an era, a release line) closes PROPERLY so the next
one opens better than the last began. Nothing carries forward by
accident; everything that crosses is named.

`close` runs the closing gauntlet over the chapter's span and writes
the CHAPTER RECORD to chapters.jsonl (hash-chained when chainlog.py is
beside it, plain append otherwise):
  SETTLED — the closing balances, each read at its source: the version
    ledger's check (double-lives named, never smoothed), the gate
    state, the trust streaks, the margin state.
  LEARNED — the chapter's losses with the precedents they left
    (neverlost). A loss that left nothing is an UNLEARNED debt: it is
    carried into the next chapter BY NAME, never dropped.
  CARRIED — every open item crossing into the next chapter, by name:
    open redemption cases with their progress, Pot candidates awaiting
    a ruling, the David-list items (double-lives, the held record),
    blocked items with their blockers (from Moving Forward's plan).
  FROZEN — a sha256 manifest of the state files the close read, so the
    closed chapter can be re-derived later and any later edit to its
    record is detectable (`verify` re-hashes and names the drift).
THE HONESTY GATE: if any source the gauntlet needs is unreadable, the
close is REFUSED as incomplete — a close that cannot prove nothing is
hidden does not happen. Unsettled items are not a reason to refuse;
they are the reason CARRIED exists. Hiding one would be.
`open` refuses while a previous chapter stands unclosed, and reports
what of its gauntlet is missing. A new chapter's opening record is the
previous close's carried list and debts, verbatim — the better opening
is literal: the next chapter starts from a written state, not memory.
Exit codes: 0 = done, 1 = refused / drift found, 2 = NOT-RUN / usage.
Run: chapter.py close <name> [--from YYYY-MM-DD] [--to YYYY-MM-DD]
     chapter.py open <name>
     chapter.py list
     chapter.py verify <name>
"""
import datetime
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BOOK = os.path.join(HERE, "chapters.jsonl")
STATE_FILES = ("versions.json", "gate.json", "trustledger.json",
               "margin.json", "neverlost.jsonl", "redeem-cases.json",
               "pot-log.jsonl")
FROZEN_FILES = STATE_FILES

try:
    import chainlog
except ImportError:
    chainlog = None


def now_stamp():
    return datetime.datetime.now().isoformat(timespec="seconds")


def today():
    return datetime.date.today().isoformat()


def read_json(name):
    """(data, problem) — problem is None when the file read cleanly."""
    path = os.path.join(HERE, name)
    if not os.path.isfile(path):
        return None, f"{name} missing"
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle), None
    except (json.JSONDecodeError, OSError) as problem:
        return None, f"{name} unreadable — {problem}"


def unwrap_record(item):
    """One book line, unwrapped: a chainlog record's entry (a JSON
    string or a dict) becomes the record itself; anything that is not
    a dict is not a record and returns None."""
    if isinstance(item, dict) and "entry" in item:
        entry = item["entry"]
        item = json.loads(entry) if isinstance(entry, str) else entry
    return item if isinstance(item, dict) else None


def read_book(path):
    """Records from a chained or plain JSONL book, oldest first. Each
    line may be a chainlog record (its entry a JSON string or dict) or
    a plain record; both shapes are the books' own formats."""
    records = []
    if not os.path.isfile(path):
        return records, None
    try:
        with open(path, encoding="utf-8") as handle:
            lines = handle.readlines()
    except OSError as problem:
        return None, f"{os.path.basename(path)} unreadable — {problem}"
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            record = unwrap_record(json.loads(line))
        except json.JSONDecodeError as problem:
            return None, (f"{os.path.basename(path)} unreadable — "
                          f"{problem}")
        if record is not None:
            records.append(record)
    return records, None


def book_records():
    """The chapter book's records, or None with NOT-RUN printed —
    the shared guard for the reading commands."""
    records, problem = read_book(BOOK)
    if problem:
        print(f"NOT-RUN: {problem}")
        return None
    return records


def append_book(record):
    text = json.dumps(record, sort_keys=True)
    if chainlog is not None:
        chainlog.append_entry(BOOK, text)
        return
    with open(BOOK, "a", encoding="utf-8") as handle:
        handle.write(text + "\n")


def file_digest(path):
    if not os.path.isfile(path):
        return None
    hasher = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


# --- the closing balances, each read at its source --------------------

def ledger_balances(entries):
    """versions.py's check, read from versions.json directly: live
    versions grouped per artifact x venue; more than one live is a
    DOUBLE-LIVE flag; a live record with no evidence is UNVERIFIED."""
    flags = []
    artifacts = sorted({row["artifact"] for row in entries})
    for artifact in artifacts:
        venues = sorted({row["venue"] for row in entries
                         if row["artifact"] == artifact})
        for venue in venues:
            live = sorted({row["version"] for row in entries
                           if row["artifact"] == artifact
                           and row["venue"] == venue
                           and row.get("status") == "live"})
            if len(live) > 1:
                flags.append(f"DOUBLE-LIVE {artifact} on {venue}: {live}")
        for row in entries:
            if (row["artifact"] == artifact and row.get("status") == "live"
                    and not str(row.get("evidence", "")).strip()):
                flags.append(f"UNVERIFIED {artifact} {row['version']} on "
                             f"{row['venue']}: live with no evidence")
    return {"artifacts": len(artifacts), "records": len(entries),
            "flags": flags}


def video_status(video):
    """gate.py's status(), verbatim: both readings or it is not real."""
    if video.get("studio_ai") == "Yes" or video.get("desc_check") == "ai_marked":
        return "ai_out"
    if video.get("studio_ai") == "blank":
        return "held_blank_ai"
    if video.get("studio_ai") == "No" and video.get("desc_check") == "clean":
        return "verified_real"
    return "provisional"


def gate_balances(state):
    counts = {"verified_real": 0, "provisional": 0,
              "held_blank_ai": 0, "ai_out": 0}
    held = []
    for video_id, video in state.get("videos", {}).items():
        status = video_status(video)
        counts[status] += 1
        if status == "held_blank_ai":
            held.append(video_id)
    counts["videos"] = sum(counts.values())
    counts["venues"] = len(state.get("venues", {}))
    return counts, held


def trust_balances(state):
    lines = {}
    for name, stream in sorted(state.get("streams", {}).items()):
        failure = stream.get("last_failure")
        lines[name] = (f"streak {stream.get('streak', 0)} "
                       f"(best {stream.get('best', 0)})"
                       + (" — last failure on record" if failure else ""))
    return lines


def inner_line(limit):
    rule = limit.get("rule")
    value = limit["limit"]
    if rule == "minus_one":
        return value - 1
    if rule == "plus_one":
        return value + 1
    if rule == "percent80":
        return round(value * 0.8)
    return value


def margin_balances(state):
    """margin.py's audit states, from margin.json's recorded practice."""
    states = {}
    for limit in state.get("limits", []):
        practice = (limit.get("practice") or {}).get("value")
        if practice is None:
            states[limit["name"]] = "UNMEASURED — no practice on record"
            continue
        inner = inner_line(limit)
        if limit.get("direction") == "min":
            state = ("BREACH" if practice < limit["limit"]
                     else "ON THE LINE" if practice < inner else "INSIDE")
        else:
            state = ("BREACH" if practice > limit["limit"]
                     else "ON THE LINE" if practice > inner else "INSIDE")
        states[limit["name"]] = (f"{state} — practice {practice} "
                                  f"{limit.get('unit', '')}, limit "
                                  f"{limit['limit']}, inner line {inner}")
    return states


# --- learned, debts, carried ------------------------------------------

def in_span(when, span):
    """(member, note) — an undated loss is never silently filtered."""
    start, end = span
    try:
        day = datetime.date.fromisoformat(str(when)[:10]).isoformat()
    except ValueError:
        return True, "undated — included, not filtered"
    if start and day < start:
        return False, ""
    if end and day > end:
        return False, ""
    return True, ""


def learned_and_debts(entries, span):
    """Effective precedent per loss (a later correction answers the
    original, neverlost's rule); UNLEARNED losses become named debts."""
    effective = {}
    order = []
    for entry in entries:
        if entry.get("kind") not in ("loss", "correction"):
            continue
        name = entry.get("name")
        if not name:
            continue
        if name not in effective:
            effective[name] = dict(entry)
            order.append(name)
        elif str(entry.get("left", "")).strip():
            effective[name]["left"] = entry["left"]
    learned, debts = [], []
    for name in order:
        entry = effective[name]
        member, note = in_span(entry.get("when", ""), span)
        if not member:
            continue
        left = str(entry.get("left", "")).strip()
        suffix = f" ({note})" if note else ""
        if not left or left == "UNLEARNED":
            debts.append(f"DEBT — the loss '{name}' ({entry.get('when')}) "
                         f"left nothing: UNLEARNED, carried by name until "
                         f"its precedent is extracted{suffix}")
        else:
            learned.append(f"{name} ({entry.get('when')}) — left: {left}"
                           f"{suffix}")
    return learned, debts


def redemption_carried(cases, trust_state):
    carried = []
    streams = (trust_state or {}).get("streams", {})
    for name, case in sorted(cases.get("streams", {}).items()):
        if case.get("status") == "redeemed":
            continue
        terms = case.get("terms", {})
        required = terms.get("required_streak")
        make_goods = terms.get("make_goods") or []
        streak = streams.get(name, {}).get("streak", 0)
        carried.append(
            f"Redemption case OPEN: {name} — status "
            f"{case.get('status')}, opened {case.get('opened')}; terms: "
            f"verified-clean streak of {required} under full scrutiny "
            f"plus {len(make_goods)} make-good(s); progress: streak "
            f"{streak}/{required}")
    return carried


def pot_carried(entries):
    latest = {}
    order = []
    for entry in entries:
        candidate = entry.get("candidate")
        if not candidate:
            continue
        if candidate not in latest:
            order.append(candidate)
        latest[candidate] = entry
    carried = []
    for candidate in order:
        entry = latest[candidate]
        if entry.get("act") == "taste":
            state = (f"tasted {entry.get('result')} — awaiting David's "
                     f"ruling")
        else:
            state = "brewed, not yet tasted — awaiting David's ruling"
        carried.append(f"Pot candidate: {candidate} — {state}")
    return carried


def blocked_items():
    """(items, problem) — Moving Forward's plan is the source for
    blocked steps; its BLOCKED section is parsed, never reinvented."""
    path = os.path.join(HERE, "forward.py")
    if not os.path.isfile(path):
        return None, "forward.py missing — blocked items cannot be read"
    try:
        proc = subprocess.run([sys.executable, path, "plan"],
                              capture_output=True, text=True, cwd=HERE,
                              timeout=180)
    except (OSError, subprocess.SubprocessError) as problem:
        return None, f"forward.py plan failed to run — {problem}"
    if proc.returncode != 0 or "Traceback" in proc.stderr:
        return None, "forward.py plan did not complete cleanly"
    items = []
    in_blocked = False
    lines = proc.stdout.splitlines()
    for index, line in enumerate(lines):
        if line.startswith("BLOCKED"):
            in_blocked = True
            continue
        if in_blocked and line and not line.startswith((" ", "-")):
            break
        if in_blocked and line.startswith("- "):
            items.append(blocked_entry(lines, index))
    return items, None


def blocked_entry(lines, index):
    """One BLOCKED item from the plan: its text plus the blocker the
    plan named for it, when it named one."""
    text = lines[index][2:].strip()
    blocker = ""
    for follow in lines[index + 1:index + 4]:
        if "blocker:" in follow:
            blocker = follow.split("blocker:", 1)[1].strip()
            break
        if follow.startswith("- "):
            break
    return (f"Blocked: {text}"
            + (f" — blocker: {blocker}" if blocker else ""))


# --- the gauntlet ------------------------------------------------------

def default_span(records):
    start = None
    for record in records:
        if record.get("kind") == "close":
            end = (record.get("span") or {}).get("to")
            if end:
                start = (datetime.date.fromisoformat(end)
                         + datetime.timedelta(days=1)).isoformat()
    return (start, today())


def gather_close(name, span):
    """(record, problems) — problems non-empty means the close must be
    refused: a source the gauntlet needs could not be read."""
    problems = []
    versions, problem = read_json("versions.json")
    if problem:
        problems.append(problem)
    gate, problem = read_json("gate.json")
    if problem:
        problems.append(problem)
    trust, problem = read_json("trustledger.json")
    if problem:
        problems.append(problem)
    margin, problem = read_json("margin.json")
    if problem:
        problems.append(problem)
    cases, problem = read_json("redeem-cases.json")
    if problem:
        problems.append(problem)
    losses, problem = read_book(os.path.join(HERE, "neverlost.jsonl"))
    if problem:
        problems.append(problem)
    pot, problem = read_book(os.path.join(HERE, "pot-log.jsonl"))
    if problem:
        problems.append(problem)
    blocked, problem = blocked_items()
    if problem:
        problems.append(problem)
    if problems:
        return None, problems

    version_rows = (versions if isinstance(versions, list)
                    else versions.get("entries", []))
    ledger = ledger_balances(version_rows)
    gate_counts, held_ids = gate_balances(gate)
    learned, debts = learned_and_debts(losses, span)
    carried = []
    for flag in ledger["flags"]:
        carried.append(f"David-list: {flag} — the disposition is David's")
    for video_id in held_ids:
        carried.append(f"David-list: {video_id} is the held blank-AI "
                       f"record — its own check is David's, change nothing")
    carried.extend(redemption_carried(cases, trust))
    carried.extend(pot_carried(pot))
    carried.extend(blocked)
    frozen = {}
    for name_of_file in FROZEN_FILES:
        digest = file_digest(os.path.join(HERE, name_of_file))
        if digest:
            frozen[name_of_file] = digest
    record = {
        "kind": "close", "chapter": name,
        "span": {"from": span[0], "to": span[1]},
        "closed_at": now_stamp(),
        "settled": {
            "ledger": (f"{ledger['artifacts']} artifacts, "
                       f"{ledger['records']} records, "
                       f"{len(ledger['flags'])} flag(s)"),
            "ledger_flags": ledger["flags"],
            "gate": (f"{gate_counts['videos']} videos: "
                     f"{gate_counts['verified_real']} verified_real, "
                     f"{gate_counts['provisional']} provisional, "
                     f"{gate_counts['held_blank_ai']} held, "
                     f"{gate_counts['ai_out']} ai_out; "
                     f"{gate_counts['venues']} venues"),
            "held_records": held_ids,
            "trust": trust_balances(trust),
            "margin": margin_balances(margin),
        },
        "learned": learned, "debts": debts, "carried": carried,
        "frozen": frozen,
    }
    return record, []


def print_close(record):
    span = record["span"]
    print(f"CHAPTER CLOSED: {record['chapter']}")
    print(f"span: {span['from'] or 'the beginning of the record'} "
          f"-> {span['to']} · closed {record['closed_at']}")
    settled = record["settled"]
    print("\nSETTLED — closing balances, read at source:")
    print(f"  ledger: {settled['ledger']}")
    for flag in settled["ledger_flags"]:
        print(f"    FLAG: {flag}")
    print(f"  gate: {settled['gate']}")
    print("  trust streaks at close:")
    for stream, line in settled["trust"].items():
        print(f"    {stream}: {line}")
    print("  margin state at close:")
    for limit, line in settled["margin"].items():
        print(f"    {limit}: {line}")
    print(f"\nLEARNED — {len(record['learned'])} loss(es) in span, "
          f"each with its precedent:")
    for line in record["learned"]:
        print(f"  - {line}")
    print(f"\nDEBTS — {len(record['debts'])} unlearned loss(es), "
          f"carried by name:")
    for line in record["debts"]:
        print(f"  - {line}")
    if not record["debts"]:
        print("  none — every loss in span left something")
    print(f"\nCARRIED — {len(record['carried'])} open item(s) crossing "
          f"into the next chapter, by name:")
    for number, line in enumerate(record["carried"], 1):
        print(f"  {number}. {line}")
    print(f"\nFROZEN — {len(record['frozen'])} state file(s) hashed at "
          f"close (chapter.py verify re-derives them):")
    for name_of_file in record["frozen"]:
        print(f"  {name_of_file}: {record['frozen'][name_of_file][:16]}…")


def chapter_states(records):
    """name -> {'state': open/closed, 'record': last record} in order."""
    states = {}
    order = []
    for record in records:
        name = record.get("chapter")
        if not name:
            continue
        if name not in states:
            order.append(name)
        states[name] = {"state": record.get("kind"), "record": record}
    return states, order


def run_close(arguments):
    if not arguments:
        print("NOT-RUN: usage — chapter.py close <name> "
              "[--from YYYY-MM-DD] [--to YYYY-MM-DD]")
        return 2
    name = arguments[0]
    span = list(default_span(read_book(BOOK)[0] or []))
    index = 1
    while index < len(arguments):
        if arguments[index] == "--from" and index + 1 < len(arguments):
            span[0] = arguments[index + 1]
            index += 2
        elif arguments[index] == "--to" and index + 1 < len(arguments):
            span[1] = arguments[index + 1]
            index += 2
        else:
            print(f"NOT-RUN: unread argument {arguments[index]}")
            return 2
    records, problem = read_book(BOOK)
    if problem:
        print(f"CLOSE REFUSED: {problem}")
        return 1
    states, _order = chapter_states(records)
    if name in states and states[name]["state"] == "close":
        print(f"CLOSE REFUSED: '{name}' is already closed — the record "
              f"never rewrites a closed chapter")
        return 1
    for other, state in states.items():
        if other != name and state["state"] == "open":
            print(f"CLOSE REFUSED: '{other}' stands open — close it "
                  f"first, by name")
            return 1
    record, problems = gather_close(name, tuple(span))
    if problems:
        print("CLOSE REFUSED — incomplete gauntlet; the close cannot "
              "prove nothing is hidden:")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    append_book(record)
    print_close(record)
    return 0


def run_open(arguments):
    if len(arguments) != 1:
        print("NOT-RUN: usage — chapter.py open <name>")
        return 2
    name = arguments[0]
    records, problem = read_book(BOOK)
    if problem:
        print(f"OPEN REFUSED: {problem}")
        return 1
    states, _order = chapter_states(records)
    for other, state in states.items():
        if state["state"] == "open":
            record = state["record"]
            print(f"OPEN REFUSED: '{other}' stands unclosed (opened "
                  f"{record.get('opened_at')}). Its closing gauntlet "
                  f"is missing in full: no SETTLED balances, no "
                  f"LEARNED list, no CARRIED list, no FROZEN manifest "
                  f"has been written for it. Close it first: "
                  f"chapter.py close \"{other}\"")
            return 1
    carried_in, debts_in, previous = [], [], None
    for record in records:
        if record.get("kind") == "close":
            previous = record
    if previous is not None:
        carried_in = list(previous.get("carried", []))
        debts_in = list(previous.get("debts", []))
    record = {"kind": "open", "chapter": name, "opened_at": now_stamp(),
              "after": previous["chapter"] if previous else None,
              "carried_in": carried_in, "debts_in": debts_in}
    append_book(record)
    print(f"CHAPTER OPENED: {name} (after "
          f"{previous['chapter'] if previous else 'no prior chapter'})")
    print(f"opening state, verbatim from the close of "
          f"{previous['chapter'] if previous else '—'}:")
    print(f"  carried in: {len(carried_in)} item(s)")
    for line in carried_in:
        print(f"    - {line}")
    print(f"  debts in: {len(debts_in)}")
    for line in debts_in:
        print(f"    - {line}")
    return 0


def run_list():
    records = book_records()
    if records is None:
        return 2
    if not records:
        print("NOT-RUN: no chapters on record — chapters.jsonl is empty")
        return 2
    states, order = chapter_states(records)
    for name in order:
        state = states[name]
        record = state["record"]
        if state["state"] == "close":
            span = record.get("span", {})
            print(f"{name}: CLOSED {record.get('closed_at')} "
                  f"(span {span.get('from') or 'start'} -> "
                  f"{span.get('to')}) · {len(record.get('carried', []))} "
                  f"carried · {len(record.get('debts', []))} debt(s)")
        else:
            print(f"{name}: OPEN since {record.get('opened_at')} "
                  f"(unclosed)")
    return 0


def closed_record(name):
    """(record, book_ok) — the close record for a chapter name, or
    (None, True) when no such close stands in a readable book."""
    records = book_records()
    if records is None:
        return None, False
    target = None
    for record in records:
        if (record.get("kind") == "close"
                and record.get("chapter") == name):
            target = record
    return target, True


def run_verify(arguments):
    if len(arguments) != 1:
        print("NOT-RUN: usage — chapter.py verify <name>")
        return 2
    target, book_ok = closed_record(arguments[0])
    if not book_ok:
        return 2
    if target is None:
        print(f"NOT-RUN: no closed chapter named '{arguments[0]}'")
        return 2
    drifted = []
    for name_of_file, digest in target.get("frozen", {}).items():
        current = file_digest(os.path.join(HERE, name_of_file))
        state = "MATCH" if current == digest else "DRIFTED"
        if current != digest:
            drifted.append(name_of_file)
        print(f"  {name_of_file}: {state}")
    if drifted:
        print(f"VERIFY: {len(drifted)} frozen file(s) changed since "
              f"the close of '{arguments[0]}' — the drift is named, "
              f"the close itself stands as written")
        return 1
    print(f"VERIFY CLEAN: every frozen file of '{arguments[0]}' "
          f"re-derives exactly")
    return 0


def main():
    arguments = sys.argv[1:]
    if not arguments:
        print("NOT-RUN: usage — close|open|list|verify (see docstring)")
        return 2
    command = arguments[0]
    if command == "close":
        return run_close(arguments[1:])
    if command == "open":
        return run_open(arguments[1:])
    if command == "list":
        return run_list()
    if command == "verify":
        return run_verify(arguments[1:])
    print("NOT-RUN: usage — close|open|list|verify (see docstring)")
    return 2


if __name__ == "__main__":
    sys.exit(main())
