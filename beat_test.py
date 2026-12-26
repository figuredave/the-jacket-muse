#!/usr/bin/env python3
"""BEAT TESTS — a due slot with no evidence in it is a skipped beat,
counted whole; a double landing never erases an earlier skip; a
beat whose evidence cannot be found answers UNMEASURABLE, never
quiet; a beat with no cadence and no landing is NEVER LANDED.
Run: python3 beat_test.py
"""
import json, os, sys, tempfile
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import beat

failures = []


def check(label, condition, evidence):
    mark = "ok" if condition else "FAIL"
    print(f"[{mark}] {label} — {evidence}")
    if not condition:
        failures.append(label)


def write_file(directory, name, text, mtime=None):
    path = os.path.join(directory, name)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    if mtime is not None:
        moment = mtime.replace(tzinfo=beat.LOCAL_ZONE).timestamp()
        os.utime(path, (moment, moment))
    return path


def fixture_beat(name, cadence, anchor, files, **extra):
    entry = {"name": name, "cadence_hours": cadence,
             "anchor": anchor, "since": anchor,
             "evidence": {"files": files, "mode": "history"}}
    entry.update(extra)
    return entry


def main():
    now = datetime(2026, 12, 21, 1, 0)
    with tempfile.TemporaryDirectory() as directory:
        write_file(directory, "metronome.log",
                   "run 2026-12-20 01:00\nrun 2026-12-20 07:00\n"
                   "run 2026-12-20 13:00\nrun 2026-12-20 19:00\n",
                   mtime=datetime(2026, 12, 20, 19, 0))
        write_file(directory, "gapper.log",
                   "run 2026-12-20 01:00\nrun 2026-12-20 19:00\n",
                   mtime=datetime(2026, 12, 20, 19, 0))
        write_file(directory, "doubler.log",
                   "run 2026-12-20 01:00\nrun 2026-12-20 19:00\n"
                   "run 2026-12-20 19:30\nrun 2026-12-20 19:45\n",
                   mtime=datetime(2026, 12, 20, 19, 45))
        metronome = fixture_beat("metronome", 6, "2026-12-20 00:00",
                                 ["metronome.log"])
        gapper = fixture_beat("gapper", 6, "2026-12-20 00:00",
                              ["gapper.log"])
        doubler = fixture_beat("doubler", 6, "2026-12-20 00:00",
                               ["doubler.log"])
        result = beat.evaluate(metronome, directory, now)
        check("a beat landing in every slot is ON BEAT",
              result["status"] == "ON BEAT" and result["skipped"] == 0,
              result["detail"])
        result = beat.evaluate(gapper, directory, now)
        check("two empty slots count as exactly 2 skipped beats",
              result["status"] == "SKIPPED" and result["skipped"] == 2,
              result["detail"])
        result = beat.evaluate(doubler, directory, now)
        check("a double landing does not erase an earlier skip",
              result["status"] == "SKIPPED" and result["skipped"] == 2,
              result["detail"])

        write_file(directory, "daily.log",
                   "summary for 2026-12-20 done\n"
                   "summary for 2026-12-21 done\n",
                   mtime=datetime(2026, 12, 21, 9, 0))
        daily = fixture_beat("dailybeat", 24, "2026-12-20 09:00",
                             ["daily.log"])
        later = datetime(2026, 12, 22, 10, 0)
        result = beat.evaluate(daily, directory, later)
        check("date-only stamps land a daily beat at its due time",
              result["status"] == "ON BEAT" and result["skipped"] == 0,
              result["detail"])

        ghost = fixture_beat("ghost", 6, "2026-12-20 00:00",
                             ["missing.log"])
        result = beat.evaluate(ghost, directory, now)
        check("missing evidence answers UNMEASURABLE, never quiet",
              result["status"] == "UNMEASURABLE"
              and "not found" in result["detail"], result["detail"])
        vague = fixture_beat(
            "vague", 1, "2026-12-20 00:00", ["metronome.log"],
            measurable=False,
            unmeasurable_reason="channel is silent when quiet")
        result = beat.evaluate(vague, directory, now)
        check("a silent-when-quiet channel is UNMEASURABLE with reason",
              result["status"] == "UNMEASURABLE"
              and "silent when quiet" in result["detail"],
              result["detail"])

        write_file(directory, "state.json", "{}\n",
                   mtime=datetime(2026, 12, 20, 20, 0))
        lastrun = {"name": "lastrun", "cadence_hours": 6,
                   "anchor": "2026-12-20 02:00",
                   "since": "2026-12-20 00:00",
                   "evidence": {"files": ["state.json"],
                                "mode": "last", "mtime_only": True}}
        result = beat.evaluate(lastrun, directory, now)
        check("a 'last' channel counts only beats after its landing",
              result["status"] == "ON BEAT" and result["skipped"] == 0
              and result["next_due"] == datetime(2026, 12, 21, 2, 0),
              result["detail"])

        write_file(directory, "never.log",
                   "baseline only, no patrol entries\n",
                   mtime=datetime(2026, 12, 20, 0, 0))
        never = {"name": "neverland", "cadence_hours": None,
                 "anchor": "2026-12-20 00:00",
                 "since": "2026-12-20 00:00",
                 "evidence": {"files": ["never.log"],
                              "marker": "patrol entry"}}
        result = beat.evaluate(never, directory, now)
        check("no cadence and no landing is NEVER LANDED",
              result["status"] == "NEVER LANDED", result["detail"])
        write_file(directory, "once.log",
                   "patrol entry 2026-12-20 08:00 done\n",
                   mtime=datetime(2026, 12, 20, 8, 0))
        once = {"name": "once", "cadence_hours": None,
                "anchor": "2026-12-20 00:00",
                "since": "2026-12-20 00:00",
                "evidence": {"files": ["once.log"],
                             "marker": "patrol entry"}}
        result = beat.evaluate(once, directory, now)
        check("a landing with no cadence reports NO CADENCE",
              result["status"] == "NO CADENCE"
              and "1 landing(s)" in result["detail"],
              result["detail"])

        future = fixture_beat("futurebeat", 24, "2026-12-25 09:00",
                              ["daily.log"])
        result = beat.evaluate(future, directory, now)
        check("a beat not yet due names its first due as next",
              result["status"] == "ON BEAT"
              and result["next_due"] == datetime(2026, 12, 25, 9, 0),
              str(result["next_due"]))

        book = {"beats": [metronome, gapper, doubler, ghost, vague]}
        book_file = os.path.join(directory, "beat.json")
        with open(book_file, "w", encoding="utf-8") as handle:
            json.dump(book, handle)
        word, lines, totals = beat.check(book_file, now)
        check("the book totals every class from the evidence",
              word == "DONE" and totals["skipped"] == 4
              and totals["unmeasurable"] == 2
              and totals["on_beat"] == 1, str(totals))
        book["beats"] = [lastrun, metronome]
        with open(book_file, "w", encoding="utf-8") as handle:
            json.dump(book, handle)
        word, lines = beat.next_lines(book_file, now)
        joined = "\n".join(lines)
        check("next lists upcoming beats in due order",
              word == "DONE"
              and joined.index("metronome") < joined.index("lastrun"),
              joined)
        word, lines, totals = beat.check(
            os.path.join(directory, "no-book.json"), now)
        check("a missing beat book answers NOT-RUN",
              word == "NOT-RUN", lines[0] if lines else "")

        hits = beat.stamps_in_text("at 2026-12-25T18:44:53Z sharp")
        check("UTC stamps convert to local time",
              hits == [(datetime(2026, 12, 25, 13, 44, 53), True)],
              str(hits))

    if failures:
        print(f"BEAT TESTS FAIL — {len(failures)} check(s) failed")
        return 1
    print("BEAT TESTS PASS — all checks green")
    return 0


if __name__ == "__main__":
    sys.exit(main())
