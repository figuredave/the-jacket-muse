#!/usr/bin/env python3
"""Tests for THE ADAPTER (adapter.py) on fixture boundaries.

Run: python3 adapter_test.py
Exit 0 = all checks pass, 1 = a check failed.
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ADAPTER = os.path.join(HERE, "adapter.py")
FAILURES = []


def check(name, condition, detail=""):
    print(("PASS " if condition else "FAIL ") + name +
          (f" — {detail}" if detail and not condition else ""))
    if not condition:
        FAILURES.append(name)


def run(home, *args):
    env = dict(os.environ, ADAPTER_HOME=home)
    return subprocess.run([sys.executable, ADAPTER, *args],
                          capture_output=True, text=True, env=env)


def entry(**overrides):
    base = {
        "id": "fixture-boundary",
        "side_a": "Side A", "side_b": "Side B",
        "crosses": "fixture items",
        "translation": "fixture translation",
        "fields_a": ["kept", "lost"],
        "homes": {"kept": "kept", "lost": None},
        "loss": "The lost field thins in translation, by design.",
        "reference": "fixture reference",
        "probe": {"kind": "schema"},
    }
    base.update(overrides)
    return base


def write_registry(home, boundaries):
    with open(os.path.join(home, "adapter.json"), "w",
              encoding="utf-8") as handle:
        json.dump({"boundaries": boundaries}, handle)


def test_lossless_refused():
    with tempfile.TemporaryDirectory() as home:
        liar = entry(id="liar", loss="This translation is lossless.")
        write_registry(home, [liar])
        out = run(home, "list")
        check("lossless claim refused at the door",
              "REFUSED liar" in out.stdout and
              "lossless" in out.stdout, out.stdout)


def test_missing_loss_refused():
    with tempfile.TemporaryDirectory() as home:
        write_registry(home, [entry(id="silent", loss="")])
        out = run(home, "check")
        check("entry with no loss line refused",
              "REFUSED silent" in out.stdout, out.stdout)


def test_dropped_field_counted():
    with tempfile.TemporaryDirectory() as home:
        write_registry(home, [entry()])
        out = run(home, "check")
        check("dropped field detected and counted",
              "DROPPED IN TRANSLATION (declared): 1 — lost"
              in out.stdout, out.stdout)
        check("check exits 1 when drops stand", out.returncode == 1)


def test_in_sync_boundary_passes():
    with tempfile.TemporaryDirectory() as home:
        clean = entry(id="clean", fields_a=["kept"],
                      homes={"kept": "kept"})
        write_registry(home, [clean])
        out = run(home, "check")
        check("in-sync boundary passes clean",
              "clean: OK" in out.stdout and out.returncode == 0,
              out.stdout)


def test_drift_flagged_with_items():
    with tempfile.TemporaryDirectory() as home:
        with open(os.path.join(home, "a.json"), "w") as handle:
            json.dump({"items": {"one": {}, "two": {}}}, handle)
        with open(os.path.join(home, "b.json"), "w") as handle:
            json.dump({"items": {"two": {}, "three": {}}}, handle)
        probe = {"kind": "pair",
                 "a": {"file": "a.json", "path": "items"},
                 "b": {"file": "b.json", "path": "items"}}
        overrides = {"id": "pair", "probe": probe,
                     "fields_a": ["kept"], "homes": {"kept": "kept"}}
        write_registry(home, [entry(**overrides)])
        out = run(home, "check")
        check("measured drop named (one)",
              "DROPPED IN TRANSLATION (measured): 1 — one" in out.stdout,
              out.stdout)
        check("drift flagged with items named (three)",
              "DRIFT" in out.stdout and "three" in out.stdout,
              out.stdout)


def test_missing_probe_side_not_run():
    with tempfile.TemporaryDirectory() as home:
        probe = {"kind": "pair",
                 "a": {"file": "absent.json", "path": "items"},
                 "b": {"file": "also-absent.json", "path": "items"}}
        dark = entry(id="dark", probe=probe)
        dark["fields_a"] = ["kept"]
        dark["homes"] = {"kept": "kept"}
        write_registry(home, [dark])
        out = run(home, "check")
        check("unreadable probe side answers NOT-RUN, never clean",
              "NOT-RUN" in out.stdout and "dark: OK" not in out.stdout,
              out.stdout)


def test_seed_and_losses():
    with tempfile.TemporaryDirectory() as home:
        out = run(home, "seed")
        check("seed writes the registry", out.returncode == 0 and
              os.path.exists(os.path.join(home, "adapter.json")),
              out.stdout)
        out = run(home, "seed")
        check("second seed refused (no silent overwrite)",
              out.returncode == 1 and "REFUSED" in out.stdout,
              out.stdout)
        out = run(home, "losses")
        check("loss ledger prints every loss line",
              out.stdout.count("LOSS LINE:") == 6, out.stdout)


def main():
    test_lossless_refused()
    test_missing_loss_refused()
    test_dropped_field_counted()
    test_in_sync_boundary_passes()
    test_drift_flagged_with_items()
    test_missing_probe_side_not_run()
    test_seed_and_losses()
    print(f"\n{7 - len(FAILURES)}/7 groups passed"
          if not FAILURES else f"\nFAILURES: {FAILURES}")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
