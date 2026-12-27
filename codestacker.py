#!/home/hatch/workspace/tools/venv/bin/python
"""THE CODE STACKER — it stacks codes when you make codes
(David, 2026-12-26 21:37 EST, verbatim): "Build something
called the code stacker it stacks codes when you make
codes. It's part of all of this. Make the code for it."

THE STACK: every code in the sandbox stands in ONE ordered
stack. A code does not float: it rests on the codes it
calls and the registers it reads, and other codes rest on
it. The stacker keeps that order as a register
(codestack.json) so a cold reader can see what the whole
estate stands on, layer by layer, and so a code made
outside the stacker stands UNSTACKED and gets named.

THE BASE IS EVIDENCE, NEVER A GUESS: a code's base is
derived from its own source — the sibling codes it imports
or calls by name (subprocess), and the shared registers it
reads or writes (the .json / .jsonl files standing in the
sandbox that its source names). A code whose source
evidences no base and no register stands in the stack
marked UNBASED — the mark is the honesty; an unmarked
floater is the one thing the stack refuses. The mark
settles on the whole evidence once every code's base
stands derived (repair, 2026-12-26, the chainlog
stackproof): a foundation code that rests on nothing is
still evidenced from the other side of the edge, by the
working codes resting on it, each derived from its own
source. UNBASED then means no base, no register, and no
working dependent evidences the code. A test dependent
alone does not settle the mark: a suite proves a code is
exercised, not that the house stands on it.

THE STACKING ACT: when a code is made, `stack <file>`
seats it — base derived from its source, the entries it
touches updated (what it rests on, what now rests on
them), layers recomputed. A seat that would close a cycle
is REFUSED by name and nothing is written.

THE HOLD CHECK: `check` walks the stack and barks by name
on CYCLE (codes resting on each other in a ring),
BASE-GONE (a named base that no longer stands), and
UNSTACKED (a code standing in the census, or a file
standing in the sandbox, with no seat in the stack). The
codification census calls this check at its own pass when
a stack register stands in its home, so a birth outside
the stacker is named at the estate's regular bookkeeping.
The census check token for this citizen is CODESTACKER.

KIN, NAMED NOT REBUILT: stackburn.py and stackproof.py
are STACKS in the other sense — pairs of citizens composed
so the pair reads what neither member reads alone (the
placed burn; proof at source). Their emergent findings
stand as evidence that this estate composes. The stacker
is the stack in THIS sense — the load order itself — and
it reads their results as evidence; it does not rebuild
them, and they stand in the stack as entries like every
other code.

Usage:
  codestacker.py build            derive the whole stack
                                  from the estate as it stands
  codestacker.py stack <file.py>  seat one newly made code
  codestacker.py check            the hold check
  codestacker.py read [--all]     the picture, layers in order
  codestacker.py status           counts only
Exit: build/stack 0 = seated, 1 = refused, 2 = NOT-RUN ·
check 0 = the stack holds, 1 = barks, 2 = NOT-RUN ·
read/status 0, 2 = NOT-RUN.
Register: codestack.json beside this file (env
CODESTACK_FILE overrides; env CODESTACK_DIR names the
estate home, CODESTACK_NAMES the NAMES.md bridge).
Working name — David's naming act governs. PLACEMENT-OWED.
--- NOTES ---
WHAT: The Code Stacker — the ordered stack of every code
in the sandbox: what each code rests on, what rests on it.
HOW IT HELPS: a new code is seated on its evidenced base
the moment it is made; cycles, vanished bases and unseated
codes are barked by name instead of drifting in silence.
WHAT IT IS FOR: David's order — the estate is part of one
thing; the stack is that thing, drawn.
--- END NOTES ---
"""
import ast
import datetime
import json
import os
import pathlib
import re
import sys

sys.setrecursionlimit(100000)

SUBPROC_ATTRS = {"run", "call", "Popen", "check_output",
                 "check_call", "system"}
PY_CALLERS = {"python", "python3"}
REGISTER_RE = re.compile(r"^[A-Za-z0-9_.-]+\.jsonl?$")
PYFILE_RE = re.compile(r"^([a-z_0-9-]+)\.py$")
NAMES_ROW_RE = re.compile(r"^\| ([^|(]+)\(([a-z_0-9]+)\.py\)")


def home_dir():
    env = os.environ.get("CODESTACK_DIR")
    if env:
        return pathlib.Path(env)
    return pathlib.Path(__file__).parent


def stack_file(home):
    env = os.environ.get("CODESTACK_FILE")
    if env:
        return pathlib.Path(env)
    return home / "codestack.json"


def names_file():
    env = os.environ.get("CODESTACK_NAMES")
    if env:
        return pathlib.Path(env)
    return (pathlib.Path.home() / "workspace" / "your_files"
            / "the-jacket" / "NAMES.md")


def load_names():
    """His names from the NAMES.md bridge, where a row names
    the file: stem -> his name. Absent file, absent names —
    the stem stands as its own name, never invented."""
    names = {}
    path = names_file()
    try:
        text = path.read_text(errors="replace")
    except OSError:
        return names
    for line in text.splitlines():
        m = NAMES_ROW_RE.match(line.strip())
        if m:
            names[m.group(2)] = m.group(1).strip().rstrip(".")
    return names


def derive(path, home, siblings, registers_on_disk):
    """The base of one code, from its own source only.
    Returns (bases, registers): sibling stems it imports or
    calls by name, and standing register files it names."""
    stem = path.stem
    try:
        source = path.read_text(errors="replace")
        tree = ast.parse(source)
    except (OSError, SyntaxError):
        return [], []
    bases = set()
    registers = set()

    def const_strs(node):
        out = []
        for sub in ast.walk(node):
            if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
                out.append(sub.value)
        return out

    # Name bindings, per scope (fix run 2026-12-26): the
    # estate's suites name their subject through bound names
    # (TOOL = os.path.join(HERE, "subject.py") at module level;
    # args = [sys.executable, TOOL] inside the runner), and the
    # binding is the evidence. A name bound in one scope to
    # strings naming MORE THAN ONE sibling .py is a slot, not
    # a citation (handover.py's `tool`, bound to each source it
    # reads in turn), and resolves nothing.
    def scope_bindings(stmts, parent):
        direct, refs = {}, {}
        def collect(node):
            if isinstance(node, (ast.FunctionDef,
                                 ast.AsyncFunctionDef, ast.ClassDef)):
                return
            if isinstance(node, (ast.Assign, ast.AnnAssign)):
                targets = node.targets if isinstance(
                    node, ast.Assign) else [node.target]
                strs0 = [c.value for c in ast.walk(node.value)
                         if isinstance(c, ast.Constant)
                         and isinstance(c.value, str)]
                rfs = {c.id for c in ast.walk(node.value)
                       if isinstance(c, ast.Name)}
                for t in targets:
                    if isinstance(t, ast.Name):
                        if strs0:
                            direct.setdefault(t.id, set()).update(strs0)
                        if rfs:
                            refs.setdefault(t.id, set()).update(rfs)
            for child in ast.iter_child_nodes(node):
                collect(child)
        for stmt in stmts:
            collect(stmt)
        env = dict(parent)
        for name, strs0 in direct.items():
            env.setdefault(name, set()).update(strs0)
        changed = True
        while changed:
            changed = False
            for name, rfs in refs.items():
                for ref in rfs:
                    extra = env.get(ref, set()) - env.get(name, set())
                    if extra:
                        env.setdefault(name, set()).update(extra)
                        changed = True
        out = {}
        for name, strs0 in env.items():
            pys = {s for s in strs0
                   if PYFILE_RE.match(s.rsplit("/", 1)[-1])
                   and s.rsplit("/", 1)[-1][:-3] in siblings}
            if len(pys) <= 1:
                out[name] = strs0
        return out

    def visit(node, env):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            local = scope_bindings(node.body, env)
            for child in node.body:
                visit(child, local)
            for dec in node.decorator_list:
                visit(dec, env)
            return
        if isinstance(node, ast.Import):
            for alias in node.names:
                top = alias.name.split(".")[0]
                if top in siblings and top != stem:
                    bases.add(top)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                top = node.module.split(".")[0]
                if top in siblings and top != stem:
                    bases.add(top)
        elif isinstance(node, ast.Call):
            fname = None
            if isinstance(node.func, ast.Attribute):
                fname = node.func.attr
            elif isinstance(node.func, ast.Name):
                fname = node.func.id
            strs = const_strs(node)
            if fname in ("import_module", "__import__",
                            "spec_from_file_location"):
                # Literal constants only: a dynamic loader's
                # variable may hold a whole table of module
                # names (misread's VERSIONS), and booking the
                # table as bases would ring the loader against
                # the modules that import it.
                for s in strs:
                    if s in siblings and s != stem:
                        bases.add(s)
            strs = strs + sorted({
                t for sub in ast.walk(node)
                if isinstance(sub, ast.Name)
                for t in env.get(sub.id, ())})
            is_subproc = (
                isinstance(node.func, ast.Attribute)
                and fname in SUBPROC_ATTRS
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id in ("subprocess", "os"))
            # sys.executable IS the interpreter: a subprocess
            # call carrying it invokes python exactly as the
            # literal "python3" does.
            uses_sys_executable = any(
                isinstance(sub, ast.Attribute)
                and sub.attr == "executable"
                and isinstance(sub.value, ast.Name)
                and sub.value.id == "sys"
                for sub in ast.walk(node))
            invokes_python = uses_sys_executable or any(
                s in PY_CALLERS or s.startswith("python3.")
                for s in strs)
            if is_subproc or invokes_python or fname in runner_funcs:
                for s in strs:
                    m = PYFILE_RE.match(s.rsplit("/", 1)[-1])
                    if m and m.group(1) in siblings and m.group(1) != stem:
                        bases.add(m.group(1))
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            tail = node.value.rsplit("/", 1)[-1]
            if REGISTER_RE.match(tail) and tail in registers_on_disk:
                registers.add(tail)
        for child in ast.iter_child_nodes(node):
            visit(child, env)

    # Local runner indirection (wrong list tranche T2,
    # 2026-12-27): a local function whose body invokes a
    # subprocess on a script handed to it as a parameter (the
    # run_member pattern in preflight.py and treatment.py) is
    # itself an invocation site. A call to such a function
    # carrying a sibling .py string rests on that sibling,
    # exactly as the direct subprocess call would. A helper
    # whose body holds no subprocess invocation fed by a
    # parameter qualifies as nothing.
    runner_funcs = set()
    for top in tree.body:
        if isinstance(top, (ast.FunctionDef, ast.AsyncFunctionDef)):
            params = {a.arg for a in top.args.args}
            for sub in ast.walk(top):
                if not isinstance(sub, ast.Call):
                    continue
                if not (isinstance(sub.func, ast.Attribute)
                        and sub.func.attr in SUBPROC_ATTRS
                        and isinstance(sub.func.value, ast.Name)
                        and sub.func.value.id in ("subprocess", "os")):
                    continue
                if any(isinstance(x, ast.Name) and x.id in params
                       for x in ast.walk(sub)):
                    runner_funcs.add(top.name)

    module_env = scope_bindings(tree.body, {})
    for stmt in tree.body:
        visit(stmt, module_env)
    return sorted(bases), sorted(registers)


def compute_layers(entries):
    """Collapse rings (SCCs), layer the rest. Returns
    (layers {stem: int|None}, cycles [[stem, ...], ...]).
    A ring's members share the ring's layer and stand named
    as a cycle; codes resting on a ring layer above it."""
    graph = {s: [b for b in e["rests_on"] if b in entries]
             for s, e in entries.items()}
    index_counter = [0]
    stack, lowlink, index, on_stack, sccs = [], {}, {}, {}, []

    def strongconnect(v):
        index[v] = lowlink[v] = index_counter[0]
        index_counter[0] += 1
        stack.append(v)
        on_stack[v] = True
        for w in graph.get(v, []):
            if w not in index:
                strongconnect(w)
                lowlink[v] = min(lowlink[v], lowlink[w])
            elif on_stack.get(w):
                lowlink[v] = min(lowlink[v], index[w])
        if lowlink[v] == index[v]:
            comp = []
            while True:
                w = stack.pop()
                on_stack[w] = False
                comp.append(w)
                if w == v:
                    break
            sccs.append(comp)

    for v in graph:
        if v not in index:
            strongconnect(v)
    unit_of = {}
    units = []
    for comp in sccs:
        uid = len(units)
        units.append(sorted(comp))
        for s in comp:
            unit_of[s] = uid
    unit_bases = []
    for uid, members in enumerate(units):
        ext = set()
        for s in members:
            for b in graph[s]:
                if unit_of[b] != uid:
                    ext.add(unit_of[b])
        unit_bases.append(ext)
    unit_layer = {}

    def ulayer(uid):
        if uid in unit_layer:
            return unit_layer[uid]
        ext = unit_bases[uid]
        unit_layer[uid] = 0 if not ext else 1 + max(ulayer(u) for u in ext)
        return unit_layer[uid]

    layers = {s: ulayer(unit_of[s]) for s in entries}
    cycles = [u for u in units if len(u) > 1]
    return layers, cycles


def refresh(entries):
    """Recompute what rests on each entry, and every layer."""
    for e in entries.values():
        e["rested_on_by"] = []
    for stem, e in entries.items():
        for b in e["rests_on"]:
            if b in entries:
                entries[b]["rested_on_by"].append(stem)
    for e in entries.values():
        e["rested_on_by"].sort()
    # THE BASE SETTLES ON THE WHOLE EVIDENCE (repair,
    # 2026-12-26, the chainlog stackproof): make_entry marks
    # a code unbased from its own source alone — no base, no
    # register. But a foundation code's evidence stands on
    # the other side of the edge: the working codes that
    # rest on it, each one derived from its own source in
    # this same pass. chainlog rests on nothing and names
    # no register, yet 32 working codes rest on it, every
    # one evidenced from its own file; its entry was the
    # most load-bearing in the estate and the mark called
    # it baseless. Once rested_on_by stands computed from
    # the files, the mark settles: a code is UNBASED only
    # when no base, no register, and no working dependent
    # evidences it. A test dependent alone does not settle
    # it — a suite proves a code is exercised, not that the
    # house stands on it, and the genome classes by working
    # dependents for the same reason.
    for e in entries.values():
        working = [d for d in e["rested_on_by"]
                   if not d.endswith("_test")]
        e["unbased"] = not e["rests_on"] and not e["registers"] \
            and not working
    layers, cycles = compute_layers(entries)
    for stem, e in entries.items():
        e["layer"] = layers[stem]
    return cycles


def make_entry(path, home, siblings, registers_on_disk, names):
    bases, registers = derive(path, home, siblings, registers_on_disk)
    return {"code": path.stem, "file": path.name,
            "name": names.get(path.stem, path.stem),
            "rests_on": bases, "registers": registers,
            "unbased": not bases and not registers,
            "layer": None, "rested_on_by": []}


def load_register(home):
    path = stack_file(home)
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def save_register(home, register):
    path = stack_file(home)
    path.write_text(json.dumps(register, separators=(",", ":"),
                               sort_keys=True) + "\n")


def stamp():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def run_build(home):
    files = sorted(home.glob("*.py"))
    if not files:
        print("NOT-RUN: no codes stand in the estate home")
        return 2
    siblings = {p.stem for p in files}
    registers_on_disk = {p.name for p in home.glob("*.json*")}
    names = load_names()
    entries = {}
    for p in files:
        e = make_entry(p, home, siblings, registers_on_disk, names)
        entries[e["code"]] = e
    cycles = refresh(entries)
    register = {"about": "THE STACK — every code in the sandbox, "
                         "what it rests on, what rests on it. "
                         "Derived from the codes' own source by "
                         "codestacker.py; never hand-guessed.",
                "built": stamp(), "entries": entries}
    save_register(home, register)
    unbased = sum(1 for e in entries.values() if e["unbased"])
    print(f"STACK BUILT — {len(entries)} codes seated · "
          f"{unbased} UNBASED · {len(cycles)} cycle(s)")
    for cyc in cycles:
        print("  CYCLE: " + " -> ".join(cyc + [cyc[0]]))
    return 0


def run_stack(home, target):
    path = pathlib.Path(target)
    if not path.is_absolute():
        path = home / path
    if not path.exists() or path.suffix != ".py":
        print(f"NOT-RUN: {target} does not stand as a code in the estate")
        return 2
    register = load_register(home)
    if register is None:
        print("NOT-RUN: no stack stands — run build first")
        return 2
    entries = register["entries"]
    files = sorted(home.glob("*.py"))
    siblings = {p.stem for p in files}
    registers_on_disk = {p.name for p in home.glob("*.json*")}
    names = load_names()
    entry = make_entry(path, home, siblings, registers_on_disk, names)
    before = {tuple(c) for c in compute_layers(entries)[1]}
    entries[entry["code"]] = entry
    cycles = refresh(entries)
    new_cycles = [c for c in cycles
                  if entry["code"] in c and tuple(c) not in before]
    if new_cycles:
        print(f"REFUSED: CYCLE — seating {entry['code']} would close "
              + " -> ".join(new_cycles[0] + [new_cycles[0][0]]))
        return 1
    register["built"] = stamp()
    save_register(home, register)
    base = ", ".join(entry["rests_on"]) if entry["rests_on"] else "no code"
    reg = ", ".join(entry["registers"]) if entry["registers"] else "no register"
    mark = " · UNBASED" if entry["unbased"] else ""
    print(f"STACKED {entry['code']} on {base} · {reg} · "
          f"layer {entry['layer']}{mark}")
    return 0


def hold_barks(home, register):
    entries = register["entries"]
    barks = []
    _, cycles = compute_layers(entries)
    for cyc in cycles:
        barks.append("CYCLE: " + " -> ".join(cyc + [cyc[0]]))
    for stem in sorted(entries):
        for b in entries[stem]["rests_on"]:
            if b not in entries or not (home / entries.get(b, {}).get("file", "")).exists():
                barks.append(f"BASE-GONE: {stem} rests on {b}, "
                             "which no longer stands")
    seated = set(entries)
    census = home / "codify.json"
    if census.exists():
        try:
            for e in json.loads(census.read_text())["entries"]:
                prog = e.get("program")
                if prog and prog.endswith(".py") and prog[:-3] not in seated:
                    barks.append(f"UNSTACKED: {prog} stands in the "
                                 "census with no seat in the stack")
        except (OSError, ValueError, KeyError):
            pass
    for p in sorted(home.glob("*.py")):
        if p.stem not in seated:
            barks.append(f"UNSTACKED: {p.name} stands in the sandbox "
                         "with no seat in the stack")
    return barks


def run_check(home):
    register = load_register(home)
    if register is None:
        print("NOT-RUN: no stack stands — run build first")
        return 2
    barks = hold_barks(home, register)
    if not barks:
        print(f"THE STACK HOLDS — {len(register['entries'])} codes, "
              "no barks")
        return 0
    print(f"THE STACK BARKS — {len(barks)}")
    for b in barks:
        print("  " + b)
    return 1


def run_read(home, show_all):
    register = load_register(home)
    if register is None:
        print("NOT-RUN: no stack stands — run build first")
        return 2
    entries = register["entries"]
    _, cycles = compute_layers(entries)
    in_cycle = {s for c in cycles for s in c}
    regs = sorted({r for e in entries.values() for r in e["registers"]})
    unbased = sorted(s for s, e in entries.items() if e["unbased"])
    print(f"THE STACK — {len(entries)} codes · built {register['built']}")
    print(f"GROUND: {len(regs)} shared registers the codes rest on")
    by_layer = {}
    for stem, e in entries.items():
        if stem not in in_cycle:
            by_layer.setdefault(e["layer"], []).append(stem)
    for layer in sorted(by_layer):
        names = sorted(by_layer[layer])
        shown = names if show_all else names[:14]
        line = f"L{layer} ({len(names)}): " + " ".join(shown)
        if len(names) > len(shown):
            line += f" +{len(names) - len(shown)} more"
        print(line)
    for cyc in cycles:
        print("CYCLE: " + " -> ".join(cyc + [cyc[0]]))
    if unbased:
        shown = unbased if show_all else unbased[:14]
        line = f"UNBASED ({len(unbased)}): " + " ".join(shown)
        if len(unbased) > len(shown):
            line += f" +{len(unbased) - len(shown)} more"
        print(line)
    return 0


def run_status(home):
    register = load_register(home)
    if register is None:
        print("NOT-RUN: no stack stands — run build first")
        return 2
    entries = register["entries"]
    _, cycles = compute_layers(entries)
    unbased = sum(1 for e in entries.values() if e["unbased"])
    top = max((e["layer"] for e in entries.values()), default=0)
    print(f"STACK — {len(entries)} codes · {top + 1} layers · "
          f"{unbased} UNBASED · {len(cycles)} cycle(s) · "
          f"built {register['built']}")
    return 0


def main(argv):
    home = home_dir()
    if not argv:
        print("NOT-RUN: usage — build|stack <file>|check|read [--all]|status")
        return 2
    verb = argv[0]
    if verb == "build":
        return run_build(home)
    if verb == "stack" and len(argv) >= 2:
        return run_stack(home, argv[1])
    if verb == "check":
        return run_check(home)
    if verb == "read":
        return run_read(home, "--all" in argv)
    if verb == "status":
        return run_status(home)
    print("NOT-RUN: usage — build|stack <file>|check|read [--all]|status")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
