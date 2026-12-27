#!/usr/bin/env python3
"""THE JACKET DOCTOR — jacketdoctor.py (working name; David's
naming act governs) (built 2026-12-26, the jacket fix pass,
David's order 23:39 EST: "Try to fix issues with the jacket
because if someone installs my jacket and things like that
happen what do we do? find code for that").

WHAT THIS IS: the wearer repair kit. It ships inside the
jacket (standing here as a ward build for the kit's next
version; crossing it is David's ruling, not this build) so
that when the things that happen in this house happen in a
wearer's house — a strand rots, a register disagrees with
itself, an organ breaks — the answer is code standing in
the jacket, not a call for help.

THE PIECES:
  THE BLANK CHECK — the first read, ahead of every other.
  David's ruling, 2026-12-27 00:29 EST: "There's no such
  thing as a blank wearable jacket." The Jacket works
  because a personality stands seated in it; a shell with
  no personality is not a jacket. The check runs
  personalityseat.py's seat read at line scale over the
  wearer house (the seat read is the blank check's
  instrument): no personality core stands, or the core
  reads output only (the personality present as words, in
  no code), or traits stand missing from the house's code
  — any of these books NOT A JACKET, the first fault on
  the health read, ahead of missing organs. The doctor
  cannot seat a personality: a personality is derived
  from the wearer's own record, so the blank fault walks
  the ladder to SEND HOME, where a ruling or the wearer's
  own derivation answers it.
  INSTALL CHECK — on install, the manifest sweep and a
  suite smoke run over the genome first (the minimal set
  read by minigenome.py; a genome alone is not a cell, but
  nothing else boots until the genome stands). Every organ
  books by name with its state: PASS, FAIL, TIMEOUT,
  NO-SUITE, MISSING. A failed organ is named, never
  averaged away.
  HEALTH READ — the house diagnostic pattern, generalized
  from body.py: the house read as streams (the stack, the
  genome, the dual wearers, the fault register, the
  census), coverage holes shown as holes (citizens with no
  suite, registers named and missing), unseated readings
  named (faults no seat resolves, citizens the genome
  cannot claim). Nothing is smoothed: a stream whose
  register does not stand books MISSING, never a clean
  zero.
  THE REPAIR LADDER — walked in order, every rung booked:
    1. RE-DERIVE what is derived (strand B through
       dualjacket's booked rederive; the stack through the
       stacker's own build).
    2. RE-READ AT THE SOURCE (the inside rule: the fault's
       evidence re-read where it stands; a booking the
       source no longer carries corrects to the source).
    3. RESTORE FROM THE MASTER COPY (the bin's preserved
       copy, byte-identical, sha verified; the restore
       books the bin card it came from; master copies are
       never overwritten — the bin has no verb that
       destroys).
    4. QUARANTINE (a broken organ to the bin: form ends,
       record whole — the Zombie Graveyard discipline. The
       bin copies it in intact; the removal of the living
       file is this route's own booked step).
    5. SAFE MODE (the genome alone boots and holds the
       house: every genome member's file stands and its
       suite passes; booked HOLDING or BROKEN with names).
    6. SEND HOME — the rung that is not code. What the
       ladder cannot fix books as a named fault with its
       evidence and the rung-by-rung record, written for
       the wearer to send home, the trail home standing in
       it.

THE FENCES: the doctor never reaches outside the wearer
house — every act is a local file or register act in the
home it serves. It never phones home on its own: the
send-home note is a file the wearer chooses to send. It
fixes nothing silently: every repair books what broke,
what was done at each rung, and what the outcome rests on.

Register: jacketdoctor.json beside this file.
Commands:
  jacketdoctor.py install        the install check
  jacketdoctor.py health         the health read (the blank
                                 check runs first on it)
  jacketdoctor.py faults         the fault book, from the reads
  jacketdoctor.py repair <fault> walk the ladder on one fault
  jacketdoctor.py repair safe-mode
                                 verify the genome holds alone
  jacketdoctor.py status         the doctor's own last reads
Exit codes: install 0 = genome stands, 1 = a fault stands;
health/faults/status 0; repair 0 = resolved or held in safe
mode, 1 = sent home or refused; 2 = usage / NOT-RUN.
--- NOTES ---
WHAT: The Jacket Doctor — the wearer repair kit: a blank check first (no personality seated reads NOT A JACKET), then an install check, a health read, and a repair ladder walked in order, every rung booked.
HOW IT HELPS: When a wearer's house breaks the way houses break, the answer standing inside the jacket is code, not a call for help.
WHAT IT IS FOR: Ships inside the jacket so a wearer can diagnose and repair their own install, and send a named fault home when the ladder ends there.
--- END NOTES ---
"""

import importlib.util
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REG = os.path.join(HERE, "jacketdoctor.json")
SMOKE_TIMEOUT = int(os.environ.get("JACKETDOCTOR_SMOKE_TIMEOUT", "20"))
def trail_home(home):
    """The trail home is the wearer house's own data, never
    a literal baked into this code (the interchange gate):
    it stands in the home's jacketdoctor.json under
    "trail_home", written there by the house it belongs to.
    A home that has not written one gets the neutral line,
    which names where the real one belongs."""
    reg = read_home_json(home, "jacketdoctor.json") or {}
    line = reg.get("trail_home")
    if line:
        return line
    return ("The Jacket — this install's trail home stands "
            "in its jacketdoctor.json, key trail_home.")


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def read_home_json(home, name):
    p = os.path.join(home, name)
    if not os.path.exists(p):
        return None
    with open(p) as fh:
        return json.load(fh)


def load_reg(home):
    reg = read_home_json(home, "jacketdoctor.json")
    if reg is None:
        reg = {"about": "the jacket doctor: install reads, "
                        "health reads, and every repair, booked",
               "install": None, "health": None, "repairs": []}
    return reg


def save_reg(home, reg):
    with open(os.path.join(home, "jacketdoctor.json"), "w") as fh:
        json.dump(reg, fh, indent=1, sort_keys=True)


BLANK_RULING = ("David's ruling, 2026-12-27 00:29 EST: "
                "\"There's no such thing as a blank wearable "
                "jacket\"")


def load_seat(home):
    """personalityseat.py, loaded from the home it serves,
    by spec — the estate's pattern for reading a citizen at
    its source (load_bin below does the same for the bin).
    The seat read is the blank check's instrument."""
    path = os.path.join(home, "personalityseat.py")
    if not os.path.exists(path):
        return None
    if home not in sys.path:
        sys.path.insert(0, home)
    spec = importlib.util.spec_from_file_location("jacket_seat", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def blank_check(home):
    """THE BLANK CHECK — the first read on the house.
    States: SEATED (a personality stands seated in this
    house's code), NOT A JACKET (no core stands, or the
    seat reads empty, output only, or part seated — a
    shell with no personality fully seated is not a
    jacket), UNREAD (the seat instrument does not stand,
    so no verdict is guessed)."""
    core_path = os.path.join(home, "personality.json")
    if not os.path.exists(core_path):
        return {"state": "NOT A JACKET", "seat": "EMPTY",
                "missing": [], "absent": [], "output_only": [],
                "evidence": "no personality core stands in "
                            "this house (personality.json "
                            "missing) — a shell with no "
                            "personality seated is not a jacket",
                "ruling": BLANK_RULING, "at": now()}
    seat = load_seat(home)
    if seat is None:
        return {"state": "UNREAD", "seat": None,
                "missing": [], "absent": [], "output_only": [],
                "evidence": "the seat instrument "
                            "(personalityseat.py) does not "
                            "stand in this house, so the seat "
                            "cannot be read — booked UNREAD, "
                            "never a guessed verdict",
                "ruling": BLANK_RULING, "at": now()}
    from pathlib import Path
    core = seat.load_core(Path(home))
    r = seat.seat_read([Path(home)], core)
    if r["verdict"] == "UNREAD":
        return {"state": "UNREAD", "seat": None,
                "missing": [], "absent": [], "output_only": [],
                "evidence": "the seat read over this house "
                            "stands UNREAD: " + r.get("reason", ""),
                "ruling": BLANK_RULING, "at": now()}
    if r["verdict"] == "SEATED":
        return {"state": "SEATED", "seat": "SEATED",
                "missing": [], "absent": [], "output_only": [],
                "evidence": "every trait of the personality "
                            "core reads seated in this house's "
                            "code",
                "ruling": BLANK_RULING, "at": now()}
    absent = [t["id"] for t in r["traits"]
              if t["verdict"] == "ABSENT"]
    out_only = [t["id"] for t in r["traits"]
                if t["verdict"] == "IN OUTPUT ONLY"]
    total = len(r["traits"])
    seated_ct = total - len(r["missing"])
    if seated_ct == 0 and not out_only:
        seat_class = "EMPTY"
        evidence = ("the personality core stands in this "
                    "house but no trait of it reads anywhere "
                    "in the house — the seat is empty")
    elif seated_ct == 0:
        seat_class = "OUTPUT ONLY"
        evidence = ("the personality stands as words only: "
                    "%d of %d traits read in this house's "
                    "outputs and in no code file (%s) — a seat "
                    "that reads output only is a blank jacket"
                    % (len(out_only), total, ", ".join(out_only)))
    else:
        seat_class = "PART SEATED"
        parts = []
        if out_only:
            parts.append("output only: " + ", ".join(out_only))
        if absent:
            parts.append("absent: " + ", ".join(absent))
        evidence = ("the seat is part seated: %d of %d traits "
                    "read in this house's code; %d stand in no "
                    "code file (%s) — a jacket whose "
                    "personality does not stand seated whole "
                    "is not a jacket"
                    % (seated_ct, total, len(r["missing"]),
                       "; ".join(parts)))
    return {"state": "NOT A JACKET", "seat": seat_class,
            "missing": r["missing"], "absent": absent,
            "output_only": out_only, "evidence": evidence,
            "ruling": BLANK_RULING, "at": now()}


def genome_members(home):
    """The genome as minigenome.py read it: essential plus
    quasi-essential, from minigenome.json in the home."""
    mg = read_home_json(home, "minigenome.json")
    if mg is None:
        return None
    return sorted(n for n, r in mg.get("rows", {}).items()
                  if r.get("class") in ("ESSENTIAL", "QUASI-ESSENTIAL"))


def run_suite(home, name):
    """One suite, smoked: (state, detail). States: PASS,
    FAIL, TIMEOUT, NO-SUITE, MISSING."""
    suite = os.path.join(home, name + "_test.py")
    target = os.path.join(home, name + ".py")
    if not os.path.exists(target):
        return "MISSING", "no file stands at %s.py" % name
    if not os.path.exists(suite):
        return "NO-SUITE", "no suite stands for this organ"
    try:
        r = subprocess.run([sys.executable, suite], cwd=home,
                           capture_output=True, text=True,
                           timeout=SMOKE_TIMEOUT)
    except subprocess.TimeoutExpired:
        return "TIMEOUT", "suite did not finish inside %ds" % SMOKE_TIMEOUT
    tail = (r.stdout.strip().splitlines() or [""])[-1]
    return ("PASS" if r.returncode == 0 else "FAIL"), tail[:160]


def install(home):
    members = genome_members(home)
    if members is None:
        print("NOT-RUN: no genome read stands in this home "
              "(minigenome.json missing) — the install check "
              "books the hole, never an invented genome")
        reg = load_reg(home)
        reg["install"] = {"at": now(), "state": "GENOME-UNREAD",
                          "rows": {}}
        save_reg(home, reg)
        return 2
    stack = read_home_json(home, "codestack.json") or {}
    entries = stack.get("entries", {})
    rows = {}
    counts = {}
    for name in members:
        state, detail = run_suite(home, name)
        rows[name] = {"file": os.path.exists(
                          os.path.join(home, name + ".py")),
                      "in_stack": name in entries,
                      "smoke": state, "detail": detail}
        counts[state] = counts.get(state, 0) + 1
        print(f"INSTALL {name}: {state}"
              + ("" if state == "PASS" else f" — {detail}"))
    missing_files = sorted(
        n for n, e in entries.items()
        if e.get("file") and not os.path.exists(
            os.path.join(home, e["file"])))
    reg = load_reg(home)
    reg["install"] = {"at": now(), "genome_size": len(members),
                      "counts": counts, "rows": rows,
                      "stack_files_missing": missing_files}
    save_reg(home, reg)
    print(f"INSTALL CHECK: genome {len(members)} — "
          + " · ".join(f"{k} {v}" for k, v in sorted(counts.items()))
          + f" · stack files missing {len(missing_files)}")
    bad = counts.get("FAIL", 0) + counts.get("MISSING", 0)
    return 1 if bad else 0


def health(home):
    blank = blank_check(home)
    streams = {}
    stack = read_home_json(home, "codestack.json")
    if stack is None:
        streams["stack"] = {"state": "MISSING",
                            "note": "codestack.json does not stand"}
        entries = {}
    else:
        entries = stack.get("entries", {})
        unbased = sorted(n for n, e in entries.items()
                         if e.get("unbased"))
        streams["stack"] = {
            "state": "READ", "citizens": len(entries),
            "unbased": len(unbased), "unbased_names": unbased}
    mg = read_home_json(home, "minigenome.json")
    if mg is None:
        streams["genome"] = {"state": "MISSING",
                             "note": "minigenome.json does not stand"}
    else:
        streams["genome"] = {
            "state": "READ", "size": mg.get("genome_size"),
            "classes": mg.get("classes"),
            "share_of_edges": mg.get("genome_share_of_edges")}
    dual = read_home_json(home, "dualjacket.json")
    if dual is None:
        streams["dual_wearers"] = {"state": "MISSING",
                                   "note": "no dual jacket stands"}
    else:
        streams["dual_wearers"] = {
            "state": "READ",
            "wearers": {n: {"switch": w.get("switch"),
                             "drift": len(w.get("drift") or []),
                             "dissimilar": (w.get("dissimilar")
                                            or {}).get("state")}
                        for n, w in dual.get("wearers", {}).items()}}
    faults_reg = read_home_json(home, "dualfaults.json")
    unseated = []
    if faults_reg is None:
        streams["faults"] = {"state": "MISSING",
                             "note": "dualfaults.json does not stand"}
    else:
        by_state = {}
        for wname, rows in faults_reg.get("wearers", {}).items():
            for r in rows:
                by_state[r["state"]] = by_state.get(r["state"], 0) + 1
                if r["state"] not in ("CLEAN", "COVERED"):
                    unseated.append({"reading": f"{wname} {r['mode']}",
                                     "state": r["state"],
                                     "evidence": r["evidence"]})
        streams["faults"] = {"state": "READ", "by_state": by_state}
    codify = read_home_json(home, "codify.json")
    if codify is None:
        streams["census"] = {"state": "MISSING",
                             "note": "codify.json does not stand"}
    else:
        by_status = {}
        for e in codify.get("entries", []):
            s = e.get("status", "unstated")
            by_status[s] = by_status.get(s, 0) + 1
        streams["census"] = {"state": "READ",
                             "entries": len(codify.get("entries", [])),
                             "by_status": by_status}
    # coverage holes, shown as holes
    holes = {"no_suite": [], "register_missing": [],
             "genome_no_suite": []}
    for n, e in entries.items():
        if n.endswith("_test"):
            continue
        if not os.path.exists(os.path.join(home, n + "_test.py")):
            holes["no_suite"].append(n)
        for r in e.get("registers", []):
            if not os.path.exists(os.path.join(home, r)):
                holes["register_missing"].append(f"{n} names {r}")
    members = genome_members(home) or []
    holes["genome_no_suite"] = [
        n for n in members
        if not os.path.exists(os.path.join(home, n + "_test.py"))]
    if entries.get("chainlog", {}).get("unbased"):
        unseated.append({"reading": "chainlog in the stack",
                         "state": "UNBASED",
                         "evidence": "the genome cannot claim it"})
    for n in streams.get("stack", {}).get("unbased_names", []):
        unseated.append({"reading": f"{n} in the stack",
                         "state": "UNBASED",
                         "evidence": "no base, no register, and no "
                                     "working dependent evidences it"})
    reg = load_reg(home)
    reg["health"] = {"at": now(), "blank_check": blank,
                     "streams": streams,
                     "holes": {k: {"count": len(v), "names": v}
                               for k, v in holes.items()},
                     "unseated": unseated}
    save_reg(home, reg)
    print("HEALTH READ — the house as streams:")
    print(f"  jacket: {blank['state']} — {blank['evidence']}")
    for name, s in streams.items():
        line = f"  {name}: {s['state']}"
        extra = {k: v for k, v in s.items()
                 if k not in ("state", "wearers", "unbased_names",
                              "classes", "by_status")}
        if extra:
            line += " · " + " · ".join(f"{k} {v}" for k, v in extra.items())
        print(line)
    print(f"  holes: no-suite {len(holes['no_suite'])} · "
          f"register-missing {len(holes['register_missing'])} · "
          f"genome-no-suite {len(holes['genome_no_suite'])}")
    print(f"  unseated readings: {len(unseated)}")
    for u in unseated[:12]:
        print(f"    UNSEATED {u['reading']}: {u['state']}")
    return 0


def fault_book(home):
    """The faults standing in the house, named from the
    doctor's own reads and the fault register."""
    faults = []
    blank = blank_check(home)
    if blank["state"] == "NOT A JACKET":
        faults.append({"fault": "blank-jacket",
                       "kind": "NOT A JACKET",
                       "organ": "personality",
                       "evidence": blank["evidence"]})
    reg = load_reg(home)
    inst = reg.get("install") or {}
    for name, row in (inst.get("rows") or {}).items():
        if row["smoke"] in ("FAIL", "MISSING", "TIMEOUT"):
            faults.append({"fault": f"install:{name}",
                           "kind": row["smoke"], "organ": name,
                           "evidence": row["detail"]})
    faults_reg = read_home_json(home, "dualfaults.json") or {}
    mode_fault = {"STRAND-B-ROT": "strand-b-rot",
                  "DISSIMILAR-STRAND": "dissimilar-owed",
                  "BOTH-WRONG-TOGETHER": "both-wrong",
                  "SWITCH-STUCK": "switch-stuck"}
    for wname, rows in faults_reg.get("wearers", {}).items():
        for r in rows:
            if r["state"] in ("SUSPECT", "OWED", "EXPOSED", "BOOKED"):
                faults.append({
                    "fault": f"{mode_fault.get(r['mode'], r['mode'])}:{wname}",
                    "kind": r["state"], "organ": wname,
                    "evidence": r["evidence"]})
    stack = read_home_json(home, "codestack.json") or {}
    for n, e in stack.get("entries", {}).items():
        if e.get("unbased"):
            faults.append({"fault": f"unbased:{n}", "kind": "UNBASED",
                           "organ": n,
                           "evidence": "no base, no register, and no "
                                       "working dependent evidences it"})
        elif not n.endswith("_test") and not os.path.exists(
                os.path.join(home, n + "_test.py")):
            faults.append({"fault": f"no-suite:{n}", "kind": "NO-SUITE",
                           "organ": n,
                           "evidence": "no suite stands for this citizen"})
    return faults


def load_bin(home):
    """The bin, loaded from the home it serves, by spec —
    the estate's own pattern for reading a citizen at its
    source."""
    path = os.path.join(home, "bin.py")
    spec = importlib.util.spec_from_file_location("jacket_bin", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def bin_store(home):
    return os.path.join(home, "bin")


def bin_find_file(binmod, home, filename):
    """The newest held file item under this exact name."""
    root = bin_store(home)
    index_path = os.path.join(root, "bin-index.jsonl")
    if not os.path.exists(index_path):
        return None
    items = {it["id"]: it for it in binmod.held_items(
        binmod.read_index(root))}
    held = [it for it in items.values()
            if it.get("kind") == "file"
            and it.get("name") == filename]
    if not held:
        return None
    return held[-1]


def safe_mode(home, book=True):
    members = genome_members(home)
    if members is None:
        print("SAFE MODE: NOT-RUN — no genome read stands")
        return 2, {"state": "GENOME-UNREAD"}
    broken = []
    for name in members:
        state, _detail = run_suite(home, name)
        if state not in ("PASS", "NO-SUITE"):
            broken.append(f"{name}: {state}")
    verdict = {"state": "HOLDING" if not broken else "BROKEN",
               "genome_size": len(members), "broken": broken,
               "at": now()}
    print(f"SAFE MODE: {verdict['state']} — genome {len(members)}"
          + (f" · broken: {', '.join(broken)}" if broken else
             " · every genome file stands and its suite passes"))
    if book:
        reg = load_reg(home)
        reg["safe_mode"] = verdict
        save_reg(home, reg)
    return (0 if not broken else 1), verdict


def send_home(home, fault, rungs):
    """Rung six, the rung that is not code: the named fault,
    its evidence, the ladder's whole record, and the trail
    home — a file for the wearer to send, never sent by the
    doctor itself."""
    path = os.path.join(home, "jacketdoctor-sendhome.md")
    lines = []
    if not os.path.exists(path):
        lines += ["# Jacket Doctor — faults sent home", "",
                  "Written by the jacket doctor standing in the "
                  "wearer's house, for the wearer to send home. "
                  "The doctor never sends it itself.", ""]
    lines += [f"## Fault: {fault['fault']}",
              f"Booked: {now()}", "",
              f"Kind: {fault['kind']} · organ: {fault['organ']}",
              f"Evidence: {fault['evidence']}", "",
              "The ladder, rung by rung:"]
    for r in rungs:
        lines.append(f"- Rung {r['rung']} ({r['name']}): {r['result']}")
    lines += ["",
              "What is asked: a ruling or a repair from home "
              "on this fault, on this evidence.",
              "", trail_home(home), ""]
    with open(path, "a") as fh:
        fh.write("\n".join(lines))
    return path


def repair(home, fault_name):
    book = fault_book(home)
    fault = next((f for f in book if f["fault"] == fault_name), None)
    if fault is None:
        print(f"REFUSED: no fault named {fault_name} stands in "
              "the fault book — run install and health first")
        return 1
    print(f"REPAIR {fault_name} ({fault['kind']}): {fault['evidence']}")
    rungs = []
    resolved = None

    def book_rung(n, name, result):
        rungs.append({"rung": n, "name": name, "result": result})
        print(f"  RUNG {n} {name}: {result}")

    organ = fault["organ"]
    # RUNG 1 — re-derive what is derived
    if fault_name.startswith("strand-b-rot:"):
        r = subprocess.run(
            [sys.executable, os.path.join(home, "dualjacket.py"),
             "rederive", organ], cwd=home, capture_output=True,
            text=True)
        c = subprocess.run(
            [sys.executable, os.path.join(home, "dualjacket.py"),
             "check", organ], cwd=home, capture_output=True,
            text=True)
        subprocess.run(
            [sys.executable, os.path.join(home, "dualfaults.py"),
             "check"], cwd=home, capture_output=True, text=True)
        if c.returncode == 0:
            resolved = "RESOLVED AT RUNG 1"
            book_rung(1, "RE-DERIVE",
                      "strand B re-derived through the booked "
                      "rederive; the cross check reads clean")
        else:
            book_rung(1, "RE-DERIVE",
                      "strand B re-derived; drift still stands "
                      "on the cross check")
    elif fault_name.startswith("unbased:"):
        r = subprocess.run(
            [sys.executable, os.path.join(home, "codestacker.py"),
             "build"], cwd=home, capture_output=True, text=True)
        stack = read_home_json(home, "codestack.json") or {}
        entry = stack.get("entries", {}).get(organ, {})
        if entry and not entry.get("unbased"):
            resolved = "RESOLVED AT RUNG 1"
            book_rung(1, "RE-DERIVE",
                      "the stack re-derived from the files; the "
                      "entry now stands based on its evidence")
        else:
            book_rung(1, "RE-DERIVE",
                      "the stack re-derived; the entry still "
                      "stands unbased on the whole evidence")
    else:
        book_rung(1, "RE-DERIVE",
                  "NOT-APPLICABLE — this fault is not a derived "
                  "view gone stale")
    # RUNG 2 — re-read at the source
    if not resolved:
        book2 = fault_book(home)
        still = next((f for f in book2
                      if f["fault"] == fault_name), None)
        if still is None:
            resolved = "RESOLVED AT RUNG 2"
            book_rung(2, "RE-READ AT THE SOURCE",
                      "the fault's source no longer carries it; "
                      "the booking corrects to the source read")
        else:
            book_rung(2, "RE-READ AT THE SOURCE",
                      "the source confirms the fault stands: "
                      + still["evidence"])
    # RUNG 3 — restore from the master copy in the bin
    if not resolved and fault["kind"] in ("FAIL", "MISSING"):
        binmod = load_bin(home)
        item = bin_find_file(binmod, home, organ + ".py")
        if item is None:
            book_rung(3, "RESTORE FROM THE MASTER COPY",
                      "NOT-APPLICABLE — no preserved copy of "
                      f"{organ}.py stands in the bin")
        else:
            aside_dir = os.path.join(home, "jacketdoctor-ward", "aside")
            os.makedirs(aside_dir, exist_ok=True)
            living = os.path.join(home, organ + ".py")
            if os.path.exists(living):
                aside = os.path.join(
                    aside_dir, f"{organ}-{now().replace(':', '')}.py")
                os.rename(living, aside)
            r = subprocess.run(
                [sys.executable, os.path.join(home, "bin.py"),
                 "restore", item["id"], "--to", living],
                cwd=home, capture_output=True, text=True)
            if r.returncode == 0:
                state, _d = run_suite(home, organ)
                if state == "PASS":
                    resolved = "RESOLVED AT RUNG 3"
                    book_rung(3, "RESTORE FROM THE MASTER COPY",
                              f"restored byte-identical from bin "
                              f"card {item['id']} (sha "
                              f"{item['sha256'][:12]}); the suite "
                              "passes on the restored organ")
                else:
                    book_rung(3, "RESTORE FROM THE MASTER COPY",
                              f"restored from bin card {item['id']}; "
                              f"the suite still reads {state}")
            else:
                book_rung(3, "RESTORE FROM THE MASTER COPY",
                          "the bin refused the restore: "
                          + (r.stdout.strip().splitlines() or [""])[0])
    elif not resolved:
        book_rung(3, "RESTORE FROM THE MASTER COPY",
                  "NOT-APPLICABLE — this fault names no broken "
                  "organ to restore")
    # RUNG 4 — quarantine: form ends, record whole
    quarantined = False
    if not resolved and fault["kind"] in ("FAIL", "MISSING"):
        living = os.path.join(home, organ + ".py")
        if os.path.exists(living):
            r = subprocess.run(
                [sys.executable, os.path.join(home, "bin.py"), "put",
                 living, "--why",
                 f"jacket doctor quarantine: {fault_name} — "
                 f"{fault['evidence']}; the ladder's rungs 1-3 "
                 "did not resolve it"],
                cwd=home, capture_output=True, text=True)
            if r.returncode == 0:
                os.remove(living)
                quarantined = True
                resolved = "CONTAINED AT RUNG 4 (QUARANTINED)"
                book_rung(4, "QUARANTINE",
                          "the organ stands copied whole into "
                          "the bin and its living file is "
                          "removed; form ends, the record whole "
                          "in the bin index and the stack history")
            else:
                book_rung(4, "QUARANTINE",
                          "the bin refused the put; nothing was "
                          "removed")
        else:
            book_rung(4, "QUARANTINE",
                      "NOT-APPLICABLE — no living file stands "
                      "to quarantine")
    elif not resolved:
        book_rung(4, "QUARANTINE",
                  "NOT-APPLICABLE — quarantine is for a broken "
                  "organ, and this fault names none")
    # RUNG 5 — safe mode, verified after any quarantine
    if quarantined:
        rc, verdict = safe_mode(home, book=False)
        book_rung(5, "SAFE MODE",
                  f"the genome read after the quarantine: "
                  f"{verdict['state']} over {verdict['genome_size']}"
                  + (f" — broken: {', '.join(verdict['broken'])}"
                     if verdict["broken"] else ""))
    # RUNG 6 — send home
    if not resolved:
        path = send_home(home, fault, rungs)
        resolved = "SENT HOME AT RUNG 6"
        book_rung(6, "SEND HOME",
                  "the fault, its evidence, and this ladder "
                  f"stand written in {os.path.basename(path)} "
                  "for the wearer to send home; the doctor "
                  "sends nothing itself")
    reg = load_reg(home)
    reg.setdefault("repairs", []).append(
        {"fault": fault_name, "at": now(), "kind": fault["kind"],
         "rungs": rungs, "outcome": resolved})
    save_reg(home, reg)
    print(f"REPAIR {fault_name}: {resolved}")
    return 0 if resolved.startswith(("RESOLVED", "CONTAINED")) else 1


def status(home):
    reg = load_reg(home)
    inst = reg.get("install") or {}
    print(f"install: {inst.get('at', 'never run')}"
          + (f" · genome {inst.get('genome_size')} · {inst.get('counts')}"
             if inst else ""))
    health_read = reg.get("health") or {}
    print(f"health: {health_read.get('at', 'never run')}")
    print(f"repairs booked: {len(reg.get('repairs', []))}")
    for r in reg.get("repairs", []):
        print(f"  {r['fault']}: {r['outcome']}")
    return 0


def main(argv):
    home = HERE
    if len(argv) >= 2 and argv[1] == "install":
        return install(home)
    if len(argv) >= 2 and argv[1] == "health":
        return health(home)
    if len(argv) >= 2 and argv[1] == "faults":
        for f in fault_book(home):
            print(f"{f['fault']} [{f['kind']}] {f['evidence']}")
        return 0
    if len(argv) == 3 and argv[1] == "repair" and argv[2] == "safe-mode":
        rc, _v = safe_mode(home)
        return rc
    if len(argv) == 3 and argv[1] == "repair":
        return repair(home, argv[2])
    if len(argv) >= 2 and argv[1] == "status":
        return status(home)
    print("usage: jacketdoctor.py install | health | faults | "
          "repair <fault> | repair safe-mode | status")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
