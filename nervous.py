#!/usr/bin/env python3
"""THE NERVOUS SYSTEM (David, 2026-12-25) — the signal layer of the
city's body. Events in one citizen must reach the citizens that react:
the Dog barks, the Medic contains, the escalation travels, the summary
carries. Before this program those signals moved by habit and cron;
the Nervous System makes them a wired system with receipts — every
signal fired, routed, and delivered on the record, or flagged where
the wire is missing.

THE BUS: nervous.jsonl, append-only, chained through chainlog when it
is importable. A signal carries its source citizen, its class (BARK /
ESCALATION / READING / RULING / COMPLETION / STALL), its addressees,
and a payload REFERENCE — the file:line or log id the signal points
at. A signal without a reference is refused at the door: the
cross-reference rule binds the nerves like everything else.

THE WIRING: nervous.json, the standing routes, each seeded from a real
signal path in this system with the source reference that proves the
path exists. Delivery is file-level only — the day file, a queue, a
log. The bus sends nothing external, ever.

Run: nervous.py wire                 seed nervous.json if absent
     nervous.py routes               show the standing wiring
     nervous.py fire <class> <source> <reference> <addressee,...>
     nervous.py deliver              deliver every pending signal
     nervous.py trace <signal-id>    fire -> route -> delivery
     nervous.py reflexes             routes with delivery evidence vs
                                     dead nerves (wired, never fired)
     nervous.py verify               replay the bus chain
Exit codes: 0 = done, 1 = refused / flagged, 2 = NOT-RUN / usage.
Env overrides: NERVOUS_BUS, NERVOUS_ROUTES, NERVOUS_DAY_FILE.
"""
import json
import os
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
CLASSES = ("BARK", "ESCALATION", "READING", "RULING", "COMPLETION",
           "STALL")

def make_route(route_id, source, signal_class, addressees,
               destination, basis, history_ref):
    return {"id": route_id, "source": source,
            "signal_class": signal_class, "addressees": addressees,
            "destination": destination, "basis": basis,
            "history_ref": history_ref}


DAY_FILE = {"kind": "day_file"}
DEFAULT_ROUTES = [
    make_route(
        "dog-barks", "dog", "BARK", ["day-file", "medic"], DAY_FILE,
        "workspace/sandbox/medic.py:171 — the Medic classes "
        "dog_barks as an escalation class; dog patrol barks are "
        "appended to the day file for the morning summary",
        "workspace/sandbox/medic-log.jsonl"),
    make_route(
        "medic-escalations", "medic", "ESCALATION",
        ["morning-summary"], DAY_FILE,
        "workspace/sandbox/medic.py:173 — escalations are the "
        "only channel that reaches David, carried by the "
        "morning summary",
        "workspace/sandbox/medic-log.jsonl"),
    make_route(
        "margin-escalations", "margin", "ESCALATION",
        ["morning-summary"], DAY_FILE,
        "workspace/sandbox/margin.py — the margin audit's "
        "flags (ON THE LINE / BREACH) are reported through "
        "the day file to the morning summary",
        "workspace/sandbox/margin.json"),
    make_route(
        "gate-fail-halt", "gate", "ESCALATION",
        ["worker-holding-item"], DAY_FILE,
        "workspace/sandbox/gate.py:110 — a canpost FAIL prints "
        "its reason and the post halts; the worker holding the "
        "item stops on it",
        "workspace/sandbox/gate-denials.jsonl"),
    make_route(
        "rabbit-barks", "rabbit", "BARK", ["day-file"], DAY_FILE,
        "workspace/sandbox/rabbit.py:5 — the Rabbit barks at "
        "pace breaks; barks are appended to the day file for "
        "the morning summary, never sent to David directly",
        "workspace/sandbox/rabbit-patrol-log.md"),
    make_route(
        "tortoise-stalls", "tortoise", "STALL", ["day-file"],
        DAY_FILE,
        "workspace/sandbox/tortoise.py:113 — a STALL line is "
        "written for any workstream silent past twice its "
        "cadence, carried by the day file",
        "workspace/sandbox/schedule-registry.json"),
    make_route(
        "owl-eagle-findings", "owl", "READING", ["rebuild-queue"],
        {"kind": "append_file", "path": "rebuild-queue.json"},
        "workspace/sandbox/owl.py:44 — FAILs from queue/patrol "
        "feed state.json's rebuild_queue, the queue the "
        "Eagle flies",
        "workspace/sandbox/owl.json"),
    make_route(
        "jacket-watch-movement", "jacket-watch", "READING",
        ["david"], DAY_FILE,
        "workspace/sandbox/cooper-continuity-2026-12-25.md:142"
        " — jacket-watch sweeps all repos; David hears only "
        "on movement (his standing exception). The bus writes "
        "the day-file note; the telling itself stays Muse's.",
        "workspace/sandbox/jacket-watch.json"),
    make_route(
        "trustledger-resets", "trustledger", "RULING",
        ["conductor"], {"kind": "record_only"},
        "CANDIDATE-WIRED, NOT ADOPTED LAW: "
        "workspace/sandbox/pot-staging/trust-gated-faders.md "
        "— the Pot's Trust-Gated Faders candidate would narrow "
        "the Mixer board on a trust reset; wired here so the "
        "reflex test can see it, marked candidate until "
        "David rules",
        None),
]


def bus_path():
    return os.environ.get(
        "NERVOUS_BUS", os.path.join(HERE, "nervous.jsonl"))


def routes_path():
    return os.environ.get(
        "NERVOUS_ROUTES", os.path.join(HERE, "nervous.json"))


def day_file_path():
    override = os.environ.get("NERVOUS_DAY_FILE")
    if override:
        return override
    stamp = datetime.now().strftime("%Y-%m-%d")
    return os.path.expanduser(os.path.join("~/memory", stamp + ".md"))


def load_chainlog():
    try:
        sys.path.insert(0, HERE)
        import chainlog
        return chainlog
    except Exception:
        return None


def append_record(payload):
    text = json.dumps(payload, sort_keys=True)
    chain = load_chainlog()
    if chain is not None:
        try:
            chain.append_entry(bus_path(), text)
            return
        except Exception:
            pass
    with open(bus_path(), "a", encoding="utf-8") as handle:
        handle.write(text + "\n")


def decode_line(line):
    try:
        record = json.loads(line)
    except json.JSONDecodeError:
        return None
    if isinstance(record, dict) and "entry" in record \
            and "hash" in record:
        try:
            return json.loads(record["entry"])
        except (json.JSONDecodeError, TypeError):
            return None
    return record if isinstance(record, dict) else None


def read_bus():
    if not os.path.isfile(bus_path()):
        return []
    payloads = []
    with open(bus_path(), encoding="utf-8") as handle:
        for line in handle:
            payload = decode_line(line)
            if payload is not None:
                payloads.append(payload)
    return payloads


def load_routes():
    if not os.path.isfile(routes_path()):
        return None
    with open(routes_path(), encoding="utf-8") as handle:
        return json.load(handle)["routes"]


def require_routes():
    """The standing wiring, or None with the NOT-RUN line printed."""
    routes = load_routes()
    if routes is None:
        print("NOT-RUN: no wiring on record — run `nervous.py wire`")
    return routes


def wire():
    if os.path.isfile(routes_path()):
        routes = load_routes()
        print(f"wiring already on record: {len(routes)} routes")
        return 0
    with open(routes_path(), "w", encoding="utf-8") as handle:
        json.dump({"routes": DEFAULT_ROUTES}, handle, indent=1)
    print(f"wired: {len(DEFAULT_ROUTES)} routes seeded")
    return 0


def find_route(routes, signal):
    for route in routes:
        source_ok = route["source"] in (signal["source"], "*")
        class_ok = route["signal_class"] in (
            signal["signal_class"], "*")
        if source_ok and class_ok:
            return route
    return None


def delivered_ids(payloads):
    done = {}
    for payload in payloads:
        if payload.get("kind") in ("DELIVERED", "UNROUTED"):
            done[payload["signal_id"]] = payload
    return done


def fire(signal_class, source, reference, addressees):
    if signal_class not in CLASSES:
        print(f"REFUSED: unknown signal class {signal_class!r} — "
              f"classes are {', '.join(CLASSES)}")
        return 1
    if not reference or not reference.strip():
        print("REFUSED: a signal without a reference does not fire — "
              "the cross-reference rule binds the nerves too")
        return 1
    if not addressees:
        print("REFUSED: a signal needs at least one addressee")
        return 1
    payloads = read_bus()
    count = sum(1 for p in payloads if p.get("kind") == "SIGNAL")
    signal_id = f"NS-{count + 1:04d}"
    append_record({
        "kind": "SIGNAL", "signal_id": signal_id,
        "signal_class": signal_class, "source": source,
        "reference": reference, "addressees": addressees,
        "at": datetime.now().isoformat(timespec="seconds")})
    print(f"FIRED {signal_id}: {signal_class} from {source} -> "
          f"{', '.join(addressees)} (ref {reference})")
    return 0


def write_destination(route, signal):
    """Write the signal to its route destination. File-level only.
    Returns a description of exactly what was written, or None."""
    destination = route["destination"]
    line = (f"- [nervous|{signal['signal_id']}] "
            f"{signal['signal_class']} from {signal['source']}: "
            f"ref {signal['reference']} "
            f"(addressed to {', '.join(signal['addressees'])})\n")
    if destination["kind"] == "day_file":
        path = day_file_path()
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(line)
        return f"day file {path}"
    if destination["kind"] == "append_file":
        path = destination["path"]
        if not os.path.isabs(path):
            path = os.path.join(HERE, path)
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(line)
        return f"file {path}"
    if destination["kind"] == "record_only":
        return "the bus record itself (record_only route)"
    return None


def deliver(routes):
    payloads = read_bus()
    done = delivered_ids(payloads)
    pending = [p for p in payloads
               if p.get("kind") == "SIGNAL"
               and p["signal_id"] not in done]
    if not pending:
        print("deliver: nothing pending")
        return 0
    flagged = 0
    for signal in pending:
        route = find_route(routes, signal)
        if route is None:
            append_record({
                "kind": "UNROUTED", "signal_id": signal["signal_id"],
                "reason": "no route matches source "
                          f"{signal['source']!r} + class "
                          f"{signal['signal_class']!r}",
                "at": datetime.now().isoformat(timespec="seconds")})
            print(f"UNROUTED {signal['signal_id']}: no route for "
                  f"{signal['source']}/{signal['signal_class']} — "
                  "flagged on the bus, never dropped")
            flagged += 1
            continue
        written = write_destination(route, signal)
        append_record({
            "kind": "DELIVERED", "signal_id": signal["signal_id"],
            "route_id": route["id"], "destination": written,
            "at": datetime.now().isoformat(timespec="seconds")})
        print(f"DELIVERED {signal['signal_id']} via route "
              f"{route['id']} -> {written}")
    return 1 if flagged else 0


def trace(signal_id):
    payloads = read_bus()
    mine = [p for p in payloads if p.get("signal_id") == signal_id]
    if not mine:
        print(f"NOT-RUN: no signal {signal_id} on the bus")
        return 2
    for payload in mine:
        kind = payload.get("kind")
        if kind == "SIGNAL":
            print(f"FIRED {signal_id}: {payload['signal_class']} "
                  f"from {payload['source']} at {payload['at']} — "
                  f"ref {payload['reference']}, addressed to "
                  f"{', '.join(payload['addressees'])}")
        elif kind == "DELIVERED":
            print(f"DELIVERED via route {payload['route_id']} -> "
                  f"{payload['destination']} at {payload['at']}")
        elif kind == "UNROUTED":
            print(f"UNROUTED: {payload['reason']} "
                  f"(flagged {payload['at']})")
    return 0


def reflexes(routes):
    payloads = read_bus()
    delivered = [p for p in payloads if p.get("kind") == "DELIVERED"]
    live, dead = [], []
    for route in routes:
        bus_hits = [p for p in delivered
                    if p.get("route_id") == route["id"]]
        history = route.get("history_ref")
        history_path = None
        if history:
            history_path = history if os.path.isabs(history) else \
                os.path.join(os.path.expanduser("~"), history)
        history_ok = bool(history_path) and os.path.exists(history_path)
        if bus_hits or history_ok:
            evidence = (f"{len(bus_hits)} bus deliver"
                        f"{'y' if len(bus_hits) == 1 else 'ies'}"
                        if bus_hits else
                        f"history on record: {history}")
            live.append((route, evidence))
        else:
            dead.append(route)
    print("REFLEXES — routes with delivery evidence:")
    for route, evidence in live:
        print(f"  LIVE  {route['id']}: {route['source']}/"
              f"{route['signal_class']} -> "
              f"{', '.join(route['addressees'])} [{evidence}]")
    print("DEAD NERVES — wired on paper, never fired:")
    for route in dead:
        print(f"  DEAD  {route['id']}: {route['source']}/"
              f"{route['signal_class']} -> "
              f"{', '.join(route['addressees'])} "
              f"(basis: {route['basis']})")
    print(f"reflexes: {len(live)} live, {len(dead)} dead")
    return 0


def verify():
    chain = load_chainlog()
    if chain is None:
        print("NOT-RUN: chainlog is not beside this program, so the "
              "bus chain cannot be replayed")
        return 2
    ok, message = chain.verify_chain(bus_path())
    print(("CLEAN: " if ok else "") + message)
    return 0 if ok else 1


def show_routes(routes):
    for route in routes:
        print(f"{route['id']}: {route['source']}/"
              f"{route['signal_class']} -> "
              f"{', '.join(route['addressees'])} "
              f"[{route['destination']['kind']}]")
        print(f"    basis: {route['basis']}")
    return 0


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    command = argv[0]
    if command == "wire":
        return wire()
    if command in ("routes", "deliver", "reflexes"):
        routes = require_routes()
        if routes is None:
            return 2
        handler = {"routes": show_routes, "deliver": deliver,
                   "reflexes": reflexes}[command]
        return handler(routes)
    if command == "fire":
        if len(argv) != 5:
            print("usage: fire <class> <source> <reference> "
                  "<addressee,addressee,...>")
            return 2
        return fire(argv[1], argv[2], argv[3],
                    [a for a in argv[4].split(",") if a])
    if command == "trace":
        if len(argv) != 2:
            print("usage: trace <signal-id>")
            return 2
        return trace(argv[1])
    if command == "verify":
        return verify()
    print(f"unknown command {command!r}")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
