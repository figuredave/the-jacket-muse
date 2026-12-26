#!/usr/bin/env python3
"""Tests for PROJECT SANDBOX (project_sandbox.py) on a miniature
estate: one healthy program, one failing-code program healed by the
twin-drift fix in the sweep's own temp estate, one failing program
with no twin (STUCK), one suite that cannot run headlessly (NOT-RUN),
and one drifted manifest healed by its own citizen's tooling.
Run: python3 project_sandbox_test.py — exit 0 only if all pass.
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import project_sandbox


HEALTHY_PROGRAM = '''"""A healthy miniature program."""


def greet(name):
    return "hello " + name
'''

HEALTHY_SUITE = '''import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import healthy


assert healthy.greet("city") == "hello city"
print("healthy suite: 1/1 passed")
'''

WIDGET_GOOD = '''"""The healthy twin."""


def measure(value):
    return value * 2
'''

WIDGET_BROKEN = '''"""The drifted twin — returns the wrong measure."""


def measure(value):
    return value * 3
'''

WIDGET_SUITE = '''import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import widget


assert widget.measure(4) == 8
print("widget suite: 1/1 passed")
'''

LONELY_PROGRAM = '''"""A program whose suite fails, with no twin."""


def answer():
    return "wrong"
'''

LONELY_SUITE = '''import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lonely


assert lonely.answer() == "right"
print("lonely suite: 1/1 passed")
'''

NEEDY_PROGRAM = '''"""A program whose suite needs an absent package."""


def ready():
    return True
'''

NEEDY_SUITE = '''import nonexistent_pkg_xyz

print("needy suite cannot start")
'''

FAKE_VERIFIER = '''"""Fake manifest verifier for the miniature estate."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    state_path = os.path.join(HERE, "drift.txt")
    state = ""
    if os.path.exists(state_path):
        state = open(state_path).read().strip()
    if state == "fixed":
        print("MANIFEST CHECK - 0 registered-but-missing, "
              "0 present-but-unregistered")
        return 0
    print("MANIFEST CHECK - 0 registered-but-missing, "
          "2 present-but-unregistered")
    return 1


if __name__ == "__main__":
    sys.exit(main())
'''

FAKE_UNITY = '''"""Fake unity for the miniature estate: build clears drift."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def build():
    with open(os.path.join(HERE, "drift.txt"), "w") as handle:
        handle.write("fixed")
    print("unity.json rebuilt")


if len(sys.argv) > 1 and sys.argv[1] == "build":
    build()
'''


def write_file(folder, name, text):
    path = os.path.join(folder, name)
    with open(path, "w") as handle:
        handle.write(text)
    return path


def build_estate(root):
    sandbox = os.path.join(root, "sandbox")
    kit = os.path.join(root, "kit")
    os.makedirs(sandbox)
    os.makedirs(kit)
    write_file(sandbox, "healthy.py", HEALTHY_PROGRAM)
    write_file(sandbox, "healthy_test.py", HEALTHY_SUITE)
    write_file(sandbox, "widget.py", WIDGET_GOOD)
    write_file(sandbox, "widget_test.py", WIDGET_SUITE)
    write_file(sandbox, "lonely.py", LONELY_PROGRAM)
    write_file(sandbox, "lonely_test.py", LONELY_SUITE)
    write_file(sandbox, "needy.py", NEEDY_PROGRAM)
    write_file(sandbox, "needy_test.py", NEEDY_SUITE)
    write_file(sandbox, "manifest_verifier.py", FAKE_VERIFIER)
    write_file(sandbox, "unity.py", FAKE_UNITY)
    write_file(kit, "widget.py", WIDGET_BROKEN)
    write_file(kit, "widget_test.py", WIDGET_SUITE)
    return sandbox, kit


def find_entry(result, label, name):
    for entry in result["homes"][label]:
        if entry["name"] == name:
            return entry
    raise AssertionError(f"no entry {label}:{name}")


from contextlib import contextmanager


@contextmanager
def mini_estate(do_fix):
    with tempfile.TemporaryDirectory() as root:
        sandbox, kit = build_estate(root)
        result = project_sandbox.sweep_estate(
            sandbox, kit, timeout=60, do_fix=do_fix, do_mutation=False)
        yield sandbox, kit, result


def test_sweep_and_fix():
    with mini_estate(True) as (sandbox, kit, result):
        assert find_entry(result, "sandbox", "healthy.py")["class"] \
            == "HEALTHY"
        assert find_entry(result, "sandbox", "widget.py")["class"] \
            == "HEALTHY"
        lonely = find_entry(result, "sandbox", "lonely.py")
        assert lonely["class"] == "FAILING-CODE", lonely
        assert any("lonely.py" in item["item"]
                   for item in result["stuck"]), result["stuck"]
        needy = find_entry(result, "sandbox", "needy.py")
        assert needy["class"] == "NOT-RUN", needy
        assert any("missing dependency" in note
                   for note in needy["notes"]), needy["notes"]
        healed = find_entry(result, "kit", "widget.py")
        assert healed["class"] == "HEALTHY", healed
        assert len(result["fixes"]) == 1, result["fixes"]
        with open(os.path.join(kit, "widget.py"), "rb") as handle:
            healed_bytes = handle.read()
        with open(os.path.join(sandbox, "widget.py"), "rb") as handle:
            assert healed_bytes == handle.read()
        assert result["data"], "manifest drift item missing"
        manifest_item = result["data"][0]
        assert manifest_item["outcome"] == "FIXED", manifest_item
        assert manifest_item["before"]["present_unregistered"] == 2
        assert manifest_item["after"]["present_unregistered"] == 0
        report = project_sandbox.render_report(result)
        assert "PROJECT SANDBOX" in report
        assert "Morning-summary lift" in report
    return "mini estate: healthy green, twin-drift healed, stuck and " \
           "not-run named, manifest rebuilt to zero drift"


def test_no_fix_leaves_failures():
    with mini_estate(False) as (sandbox, kit, result):
        assert find_entry(result, "kit", "widget.py")["class"] \
            == "FAILING-CODE"
        assert any("fix pass disabled" in item["attempt"]
                   for item in result["stuck"])
    return "with --no-fix the drifted twin stays failing and is named"


def main():
    tests = [test_sweep_and_fix, test_no_fix_leaves_failures]
    passed = 0
    for test in tests:
        message = test()
        passed += 1
        print(f"PASS {test.__name__}: {message}")
    print(f"PROJECT SANDBOX TESTS: {passed}/{len(tests)} passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
