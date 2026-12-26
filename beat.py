#!/usr/bin/env python3
"""CAN'T SKIP A BEAT — the absence patrol, third leg of pace
(built 2026-12-25, David's order: "Can't skip a beat — write
the code").

The Rabbit catches work moving too FAST. The Tortoise catches work
moving too SLOW. Can't Skip a Beat catches the beat that never landed
at all: a patrol that never fired, a summary that never arrived, a
sweep that quietly didn't run. A skipped beat is the silent failure —
invisible to every speed check, because nothing happened to measure.

THE BEAT BOOK (beat.json, beside this file) holds every recurring
obligation with its cadence and its EVIDENCE: where a landed beat
leaves its mark (a log's dated entries, a state file's mtime, a day
file's audit lines). Skips are counted from the evidence, never from
hope: a due slot with no mark in it is a skipped beat, counted whole.

THE LAW: a skipped beat is never covered by a later double-beat. Two
summaries tomorrow do not un-skip today's — the count runs slot by
slot, so a later landing can only fill its own slot. The skip stays
on the record: the beat book keeps the count, and a skip with a
lesson is recorded in neverlost (Loss, Never Forgotten) like any
other loss — the book keeps the count, neverlost keeps the story.

An obligation whose evidence cannot be found — or whose channel
cannot tell a landed quiet beat from a skipped one — is UNMEASURABLE:
named in the book, never assumed fine.

Evidence stamps are generous by design: any dated mark inside a slot
counts as that slot's landing, so a reported skip means no mark of
any kind fell there. Date-only stamps can only prove a landing for
daily-or-slower beats (they are placed at the beat's own due time);
for faster beats a bare date proves nothing and is ignored.

Usage:
  beat.py check   (exit 0 = every measurable beat on beat,
                   1 = skipped beats found, 2 = NOT-RUN)
  beat.py next    (upcoming beats in due order)
BEAT_BOOK / BEAT_NOW (ISO datetime) override, for tests.
"""
import glob, json, math, os, re, sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
LOCAL_ZONE = ZoneInfo("America/New_York")
FULL_STAMP = re.compile(
    r"(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})(?::(\d{2}))?"
    r"\s*(Z|[+-]\d{2}:?\d{2})?")
DATE_ONLY = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
TIME_ONLY = re.compile(r"\b(\d{2}):(\d{2})\b")
NAME_DATE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")


def full_stamp_from(match):
    """One FULL_STAMP match -> naive local datetime (or None)."""
    groups = match.groups()
    try:
        stamp = datetime(int(groups[0]), int(groups[1]), int(groups[2]),
                         int(groups[3]), int(groups[4]),
                         int(groups[5]) if groups[5] else 0)
    except ValueError:
        return None
    suffix = groups[6]
    if not suffix:
        return stamp
    if suffix == "Z":
        offset = timedelta(0)
    else:
        digits = suffix[1:].replace(":", "")
        offset = timedelta(hours=int(digits[:2]),
                           minutes=int(digits[2:]))
        if suffix[0] == "-":
            offset = -offset
    aware = (stamp - offset).replace(tzinfo=timezone.utc)
    return aware.astimezone(LOCAL_ZONE).replace(tzinfo=None)


def stamps_in_text(text):
    """All (stamp, has_time) marks in a text. A date inside a full
    datetime is not counted twice."""
    found, spans = [], []
    for match in FULL_STAMP.finditer(text):
        stamp = full_stamp_from(match)
        if stamp is not None:
            found.append((stamp, True))
            spans.append(match.span())
    for match in DATE_ONLY.finditer(text):
        if any(start <= match.start() < end for start, end in spans):
            continue
        try:
            stamp = datetime(int(match.group(1)), int(match.group(2)),
                             int(match.group(3)))
        except ValueError:
            continue
        found.append((stamp, False))
    return found


def stamps_in_line(line, filename):
    """Marks on one evidence line; a bare HH:MM takes its date from
    a dated filename (the day files' audit lines work this way)."""
    hits = stamps_in_text(line)
    if hits:
        return hits
    time_match = TIME_ONLY.search(line)
    name_match = NAME_DATE.search(os.path.basename(filename))
    if not (time_match and name_match):
        return []
    try:
        stamp = datetime(int(name_match.group(1)),
                         int(name_match.group(2)),
                         int(name_match.group(3)),
                         int(time_match.group(1)),
                         int(time_match.group(2)))
    except ValueError:
        return []
    return [(stamp, True)]


def evidence_files(patterns, base_dir):
    paths = []
    for pattern in patterns:
        full = pattern if os.path.isabs(pattern) else os.path.join(
            base_dir, pattern)
        for path in sorted(glob.glob(full)):
            if os.path.isfile(path) and path not in paths:
                paths.append(path)
    return paths


def read_text(path):
    try:
        with open(path, encoding="utf-8", errors="ignore") as handle:
            return handle.read()
    except OSError:
        return ""


def marked_stamps(path, marker):
    """Stamps from the lines of one file that carry the marker."""
    label = os.path.basename(path)
    found = []
    for line in read_text(path).splitlines():
        if marker not in line.lower():
            continue
        for stamp, has_time in stamps_in_line(line, path):
            found.append((stamp, has_time, label + " marked line"))
    return found


def collect_stamps(beat, base_dir):
    """Return (stamps, paths): stamps are (stamp, has_time, where).
    A marked line is evidence; a file's mtime is evidence only for
    unmarked channels (a shared log's mtime proves nothing about
    one marked section inside it)."""
    spec = beat.get("evidence") or {}
    paths = evidence_files(spec.get("files") or [], base_dir)
    marker = (spec.get("marker") or "").lower()
    stamps = []
    for path in paths:
        label = os.path.basename(path)
        if marker:
            stamps.extend(marked_stamps(path, marker))
            continue
        if not spec.get("mtime_only"):
            for stamp, has_time in stamps_in_text(read_text(path)):
                stamps.append((stamp, has_time, label + " content"))
        try:
            mtime = datetime.fromtimestamp(
                os.path.getmtime(path), LOCAL_ZONE).replace(tzinfo=None)
        except OSError:
            mtime = None
        if mtime is not None:
            stamps.append((mtime, True, label + " mtime"))
    return stamps, paths


def usable_stamps(beat, stamps, anchor):
    """Apply the evidence rules: date-only marks placed at the due
    time for daily-or-slower beats, dropped for faster ones; a
    'last' channel keeps only its newest mark."""
    cadence = beat.get("cadence_hours")
    usable = []
    for stamp, has_time, where in stamps:
        if has_time:
            usable.append((stamp, where))
        elif cadence is not None and cadence >= 24 and anchor:
            placed = stamp.replace(hour=anchor.hour,
                                   minute=anchor.minute, second=0)
            usable.append((placed, where + " (date only, at due time)"))
    spec = beat.get("evidence") or {}
    if spec.get("mode") == "last" and usable:
        usable = [max(usable, key=lambda item: item[0])]
    return usable


def parse_book_stamp(text):
    if not text:
        return None
    try:
        stamp = datetime.fromisoformat(str(text))
    except ValueError:
        return None
    return stamp.replace(tzinfo=None)


def slot_grid(anchor, interval, since, now):
    first = 0
    if since > anchor:
        first = math.ceil((since - anchor) / interval)
    dues, due = [], anchor + first * interval
    while due <= now + 2 * interval or not dues:
        dues.append(due)
        due += interval
    return dues


def slot_start(anchor, interval, stamp):
    steps = math.floor((stamp - anchor) / interval)
    return anchor + steps * interval


def count_slots(beat, usable, anchor, now):
    """Walk the due grid slot by slot. A landing fills only its own
    slot — the double-beat law is structural here, not a note."""
    interval = timedelta(hours=beat["cadence_hours"])
    since = parse_book_stamp(beat.get("since")) or anchor
    landed = sorted(stamp for stamp, where in usable if stamp <= now)
    counted_from = None
    spec = beat.get("evidence") or {}
    if spec.get("mode") == "last" and landed:
        counted_from = slot_start(anchor, interval, landed[-1])
    skipped, due_count, landed_count = [], 0, 0
    pending, future = None, None
    for due in slot_grid(anchor, interval, since, now):
        if counted_from is not None and due < counted_from:
            continue
        slot_end = due + interval
        hit = any(due <= stamp < slot_end for stamp in landed)
        if slot_end <= now:
            due_count += 1
            if hit:
                landed_count += 1
            else:
                skipped.append(due)
        elif due <= now and pending is None:
            pending = (due, hit)
        elif due > now and future is None:
            future = due
    next_due = None
    if pending is not None:
        next_due = pending[0] + interval if pending[1] else pending[0]
    elif future is not None:
        next_due = future
    return {"skipped": skipped, "due": due_count,
            "landed": landed_count, "next_due": next_due}


def format_stamp(stamp):
    return stamp.strftime("%Y-%m-%d %H:%M")


def evaluate(beat, base_dir, now):
    """One beat -> its verdict dict. Statuses: ON BEAT, SKIPPED,
    UNMEASURABLE, NEVER LANDED, NO CADENCE."""
    result = {"name": beat.get("name", "?"), "status": None,
              "detail": "", "skipped": 0, "next_due": None,
              "last": None}
    stamps, paths = collect_stamps(beat, base_dir)
    anchor = parse_book_stamp(beat.get("anchor"))
    usable = usable_stamps(beat, stamps, anchor)
    past = [item for item in usable if item[0] <= now]
    cadence = beat.get("cadence_hours")
    if past and cadence is not None and anchor is not None:
        since = parse_book_stamp(beat.get("since")) or anchor
        grid = slot_grid(anchor, timedelta(hours=cadence), since, now)
        if grid:
            past = [item for item in past if item[0] >= grid[0]]
    if past:
        result["last"] = max(past, key=lambda item: item[0])
    if beat.get("measurable") is False:
        result["status"] = "UNMEASURABLE"
        result["detail"] = beat.get("unmeasurable_reason") or (
            "evidence channel cannot prove landings")
        return result
    if not paths:
        wanted = (beat.get("evidence") or {}).get("files") or ["<none>"]
        result["status"] = "UNMEASURABLE"
        result["detail"] = ("evidence source not found: "
                            + ", ".join(wanted))
        return result
    if beat.get("cadence_hours") is None or anchor is None:
        if not past:
            result["status"] = "NEVER LANDED"
            result["detail"] = ("no cadence on record and no landing "
                                "in the evidence — this beat has "
                                "never landed")
        else:
            result["status"] = "NO CADENCE"
            result["detail"] = (
                f"{len(past)} landing(s) on record — no due grid "
                "exists to count skips against")
        return result
    counted = count_slots(beat, usable, anchor, now)
    result["skipped"] = len(counted["skipped"])
    result["next_due"] = counted["next_due"]
    if counted["skipped"]:
        result["status"] = "SKIPPED"
        result["detail"] = (
            f"{len(counted['skipped'])} beat(s) never landed (first "
            f"{format_stamp(counted['skipped'][0])}); "
            f"{counted['landed']} of {counted['due']} due beats landed")
    else:
        result["status"] = "ON BEAT"
        result["detail"] = (f"{counted['landed']} of {counted['due']} "
                            "due beats landed")
    return result


def last_phrase(result):
    if result["last"] is None:
        return "no landing on record"
    stamp, where = result["last"]
    return f"last landed {format_stamp(stamp)} ({where})"


def check_line(result):
    line = f"{result['name']:26} {result['status']} — {result['detail']}"
    line += f"; {last_phrase(result)}"
    if result["next_due"] is not None:
        line += f"; next due {format_stamp(result['next_due'])}"
    return line


def load_book(book_file):
    if not os.path.exists(book_file):
        return None
    try:
        with open(book_file, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return None


def check(book_file, now):
    book = load_book(book_file)
    if book is None:
        return "NOT-RUN", [f"NOT-RUN: no beat book at {book_file}"], {}
    base_dir = os.path.dirname(os.path.abspath(book_file))
    totals = {"skipped": 0, "on_beat": 0, "unmeasurable": 0,
              "never_landed": 0, "no_cadence": 0}
    lines = []
    for beat in book.get("beats") or []:
        result = evaluate(beat, base_dir, now)
        lines.append(check_line(result))
        totals["skipped"] += result["skipped"]
        key = result["status"].lower().replace(" ", "_")
        if key in totals and key != "skipped":
            totals[key] += 1
    return "DONE", lines, totals


def next_lines(book_file, now):
    book = load_book(book_file)
    if book is None:
        return "NOT-RUN", [f"NOT-RUN: no beat book at {book_file}"]
    base_dir = os.path.dirname(os.path.abspath(book_file))
    dated, undated = [], []
    for beat in book.get("beats") or []:
        result = evaluate(beat, base_dir, now)
        if result["next_due"] is not None:
            dated.append((result["next_due"], result))
        else:
            undated.append(result)
    lines = []
    for due, result in sorted(dated, key=lambda item: item[0]):
        if due <= now:
            when = f"DUE NOW (pending since {format_stamp(due)})"
        else:
            gap = due - now
            hours = int(gap.total_seconds() // 3600)
            minutes = int((gap.total_seconds() % 3600) // 60)
            when = f"in {hours}h {minutes:02d}m"
        lines.append(f"{format_stamp(due)} — {result['name']:26} "
                     f"{when}; {last_phrase(result)}")
    for result in undated:
        lines.append(f"no due grid — {result['name']:26} "
                     f"{result['status']}; {last_phrase(result)}")
    return "DONE", lines


def main():
    args = sys.argv[1:]
    if args not in (["check"], ["next"]):
        print(__doc__)
        return 2
    book_file = os.environ.get(
        "BEAT_BOOK", os.path.join(HERE, "beat.json"))
    raw_now = os.environ.get("BEAT_NOW")
    now = parse_book_stamp(raw_now) if raw_now else datetime.now(
        LOCAL_ZONE).replace(tzinfo=None)
    if args == ["next"]:
        word, lines = next_lines(book_file, now)
        for line in lines:
            print(line)
        return 0 if word == "DONE" else 2
    word, lines, totals = check(book_file, now)
    for line in lines:
        print(line)
    if word == "NOT-RUN":
        return 2
    print(f"BEAT BOOK — {totals['on_beat']} on beat, "
          f"{totals['skipped']} skipped beat(s), "
          f"{totals['unmeasurable']} unmeasurable, "
          f"{totals['never_landed']} never landed, "
          f"{totals['no_cadence']} without cadence")
    if totals["skipped"]:
        print(f"CAN'T SKIP A BEAT BARKS — {totals['skipped']} "
              "beat(s) never landed")
        return 1
    print("ON BEAT — every measurable beat landed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
