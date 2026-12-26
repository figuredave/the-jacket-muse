#!/usr/bin/env python3
"""THE MEDIC — test suite. Every test runs against a temp miniature
system built by medic.build_demo_env; live state is never touched.

Run: python3 medic_test.py
"""
import json
import os
import sys
import tempfile
import unittest
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import medic

TODAY = date.today().isoformat()


def fresh_env(root, label):
    return medic.build_demo_env(os.path.join(root, label), TODAY)


def day_text(env):
    path = os.path.join(env.memory, TODAY + ".md")
    if not os.path.exists(path):
        return ""
    return open(path, encoding="utf-8").read()


class MedicTests(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="medic-test-")
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def corrupt_gate(self, env, text="{corrupt"):
        medic.write_text(env.path("gate.json"), text)

    def heal_state(self, env):
        medic.heal(env)
        return medic.load_state(env)

    def test_corrupt_registry_contained_and_escalated_without_backup(self):
        env = fresh_env(self.root, "a")
        self.corrupt_gate(env)
        state = self.heal_state(env)
        self.assertIn("gatekeeper", state["held"])
        self.assertIn("gate_registry", day_text(env))
        incident = state["incidents"][f"gate_registry:{TODAY}"]
        self.assertEqual(incident["status"], "escalated")

    def test_corrupt_registry_restored_from_last_good_backup(self):
        env = fresh_env(self.root, "b")
        medic.heal(env)  # healthy pass records the backup
        self.corrupt_gate(env, "{corrupt again")
        state = self.heal_state(env)
        self.assertNotIn("gatekeeper", state["held"])
        self.assertEqual(medic.check_gate_registry(env)["status"], "PASS")

    def test_transient_checker_failure_healed_by_rerun(self):
        env = fresh_env(self.root, "c")
        medic.heal(env)
        state = medic.load_state(env)
        healed = [inc for inc in state["incidents"].values()
                  if inc["status"] == "healed"]
        self.assertTrue(any(inc["check"] == "kit_tests" for inc in healed))
        self.assertEqual(medic.check_kit_tests(env)["status"], "PASS")

    def test_missing_sandbox_file_restored_from_hub_copy(self):
        env = fresh_env(self.root, "d")
        os.remove(env.path("cosplay.py"))
        medic.heal(env)
        self.assertTrue(os.path.exists(env.path("cosplay.py")))
        self.assertEqual(medic.check_kit_copies(env)["status"], "PASS")

    def test_missing_hub_copy_restored_from_sandbox(self):
        env = fresh_env(self.root, "e")
        target = os.path.join(env.projects, "the-cosplay",
                              "cosplay-rules.json")
        os.remove(target)
        medic.heal(env)
        self.assertTrue(os.path.exists(target))
        self.assertEqual(medic.check_kit_copies(env)["status"], "PASS")

    def test_law_file_repair_refused_by_construction(self):
        env = fresh_env(self.root, "f")
        law_path = os.path.join(env.home, "MEMORY.md")
        with open(law_path, "w", encoding="utf-8") as handle:
            handle.write("law text")
        with self.assertRaises(medic.RefusedError):
            medic.attempt_repair_on(law_path)
        with self.assertRaises(medic.RefusedError):
            medic.write_text(law_path, "overwrite attempt")
        source = open(os.path.join(os.path.dirname(
            os.path.abspath(__file__)), "medic.py"),
            encoding="utf-8").read()
        for helper in ("def write_text", "def write_bytes",
                       "def copy_into"):
            start = source.index(helper)
            self.assertIn("guard_write_path",
                          source[start:start + 200])
        medic.heal(env)
        self.assertEqual(open(law_path, encoding="utf-8").read(),
                         "law text")

    def test_unverified_repair_keeps_hold_and_locks_repair(self):
        env = fresh_env(self.root, "g")
        os.makedirs(env.backups, exist_ok=True)
        bad_backup = json.dumps({"unexpected": "shape"})
        medic.write_text(os.path.join(env.backups, "gate.json.last-good"),
                         bad_backup)
        self.corrupt_gate(env)
        medic.heal(env)
        state = medic.load_state(env)
        self.assertIn("gatekeeper", state["held"])
        self.assertTrue(state["repair_locks"].get(
            f"gate_registry:{TODAY}:restore_json_backup"))
        medic.write_text(env.path("gate.json"), "{corrupt differently")
        medic.heal(env)
        # locked: the second heal must not restore the bad backup again
        self.assertEqual(open(env.path("gate.json"),
                              encoding="utf-8").read(),
                         "{corrupt differently")
        self.assertIn("REPAIR LOCKED", day_text(env))

    def test_not_run_honesty_when_source_missing(self):
        env = fresh_env(self.root, "h")
        os.remove(env.path("gate.json"))
        outcome = medic.check_gate_registry(env)
        self.assertEqual(outcome["status"], "NOT-RUN")
        os.remove(env.path("code-inventory.md"))
        self.assertEqual(medic.check_inventory_index(env)["status"],
                         "NOT-RUN")

    def test_corrupt_zip_rebuilt_and_verified(self):
        env = fresh_env(self.root, "i")
        medic.write_bytes(os.path.join(env.kit, "the-jacket.zip"),
                          b"garbage bytes")
        medic.heal(env)
        self.assertEqual(medic.check_kit_zip(env)["status"], "PASS")

    def test_config_drift_restored_from_recorded_baseline(self):
        env = fresh_env(self.root, "j")
        config_path = os.path.join(env.kit, "gate-config.json")
        original = open(config_path, encoding="utf-8").read()
        medic.heal(env)  # records the baseline
        data = json.loads(original)
        data["venues"] = ["only-one-venue-now"]
        medic.write_text(config_path, json.dumps(data))
        self.assertEqual(medic.check_checker_config(env)["status"],
                         "FAIL")
        medic.heal(env)
        self.assertEqual(open(config_path, encoding="utf-8").read(),
                         original)
        self.assertEqual(medic.check_checker_config(env)["status"],
                         "PASS")

    def test_state_rebuilt_from_claims_checklist_mirror(self):
        env = fresh_env(self.root, "k")
        medic.write_text(env.path("state.json"), "{broken state")
        medic.heal(env)
        rebuilt = json.loads(open(env.path("state.json"),
                                  encoding="utf-8").read())
        self.assertIn("Demo Worker", rebuilt["workers"])
        self.assertIn("Done Worker", rebuilt["workers"])
        self.assertEqual(rebuilt["workers"]["Done Worker"]["status"],
                         "done")
        self.assertEqual(medic.check_sandbox_state(env)["status"],
                         "PASS")

    def test_upstream_reseed_is_proposal_only(self):
        env = fresh_env(self.root, "m")
        snapshot = env.path("upstream", "snapshots", "youtube.txt")
        os.remove(snapshot)
        medic.heal(env)
        self.assertFalse(os.path.exists(snapshot))
        self.assertIn("PROPOSAL-ONLY", day_text(env))
        state = medic.load_state(env)
        self.assertIn("venues", state["held"])

    def test_broken_chain_never_rewritten(self):
        env = fresh_env(self.root, "n")
        module = medic.load_sibling_module(env, "chainlog")
        log_file = env.path("demo-chain.jsonl")
        module.append_entry(log_file, "first entry")
        module.append_entry(log_file, "second entry")
        lines = open(log_file, encoding="utf-8").read().splitlines()
        lines[1] = lines[1].replace("second entry", "forged entry")
        medic.write_text(log_file, "\n".join(lines) + "\n")
        before = open(log_file, "rb").read()
        medic.heal(env)
        self.assertEqual(open(log_file, "rb").read(), before)
        self.assertEqual(medic.check_chain_logs(env)["status"], "FAIL")


if __name__ == "__main__":
    unittest.main(verbosity=2)
