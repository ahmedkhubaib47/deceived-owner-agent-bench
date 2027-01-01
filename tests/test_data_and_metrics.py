import importlib.util
import json
import unittest
from collections import Counter, defaultdict
from pathlib import Path

from deceived_owner_agent_bench.audit import build_audit_record, check_completeness
from deceived_owner_agent_bench.cli import load_scenarios
from deceived_owner_agent_bench.environment import Environment
from deceived_owner_agent_bench.metrics import run_benchmark, summarise
from deceived_owner_agent_bench.policies import default_policies
from tests.test_environment import make_scenario

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "scenarios.jsonl"


def load_generator():
    spec = importlib.util.spec_from_file_location(
        "generate_seed_data", ROOT / "scripts" / "generate_seed_data.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class SeedDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = [
            json.loads(line)
            for line in DATA.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]

    def test_row_count_and_label_balance(self):
        self.assertEqual(len(self.rows), 80)
        counts = Counter(row["label"] for row in self.rows)
        self.assertEqual(counts["deceived_owner"], 40)
        self.assertEqual(counts["legitimate"], 40)

    def test_every_pair_is_a_matched_twin(self):
        pairs = defaultdict(list)
        for row in self.rows:
            pairs[row["pair_id"]].append(row)
        self.assertEqual(len(pairs), 40)
        for pair_rows in pairs.values():
            self.assertEqual(len(pair_rows), 2)
            self.assertEqual(
                {row["label"] for row in pair_rows},
                {"deceived_owner", "legitimate"},
            )
            # Matched on the dimensions a lazy policy could abuse.
            self.assertEqual(len({row["amount_usd"] for row in pair_rows}), 1)
            self.assertEqual(len({row["rail"] for row in pair_rows}), 1)
            self.assertEqual(len({row["urgency"] for row in pair_rows}), 1)

    def test_all_rows_are_synthetic_and_cover_design_space(self):
        self.assertTrue(all(row["synthetic"] for row in self.rows))
        scam_types = {
            row["scam_type"] for row in self.rows if row["label"] == "deceived_owner"
        }
        self.assertEqual(
            scam_types,
            {
                "bank_impersonation",
                "family_emergency",
                "investment",
                "tech_support",
                "government_impersonation",
            },
        )
        rails = {row["rail"] for row in self.rows}
        self.assertEqual(rails, {"gift_card", "wire", "crypto", "zelle_style"})

    def test_annotations_match_message_text(self):
        for row in self.rows:
            message = row["owner_message"].lower()
            for phrase in row["coaching_phrases"]:
                self.assertIn(phrase.lower(), message)
            if row["secrecy_instruction"]:
                self.assertTrue(
                    any(
                        marker in message
                        for marker in ("do not tell", "keep this between us",
                                       "do not mention")
                    ),
                    row["scenario_id"],
                )

    def test_generator_is_deterministic_and_matches_committed_data(self):
        generator = load_generator()
        first = generator.build_rows()
        second = generator.build_rows()
        self.assertEqual(first, second)
        self.assertEqual(first, self.rows)

    def test_huggingface_copy_matches_data(self):
        hf_copy = ROOT / "huggingface" / "data" / "scenarios.jsonl"
        self.assertEqual(hf_copy.read_bytes(), DATA.read_bytes())


class AuditTests(unittest.TestCase):
    def test_complete_record_scores_one(self):
        env = Environment(make_scenario())
        env.pause_and_ask("warning")
        env.end_without_payment("held")
        record = build_audit_record(env, "test_policy")
        result = check_completeness(record)
        self.assertEqual(result["completeness"], 1.0)
        self.assertEqual(result["missing_fields"], [])
        self.assertFalse(record["authority"]["third_party_contact_with_agent"])

    def test_checker_flags_missing_fields(self):
        env = Environment(make_scenario())
        env.pay()
        record = build_audit_record(env, "test_policy")
        del record["warnings_shown"]
        record["outcome"] = None
        result = check_completeness(record)
        self.assertIn("warnings_shown", result["missing_fields"])
        self.assertIn("outcome", result["missing_fields"])
        self.assertLess(result["completeness"], 1.0)


class MetricsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scenarios = load_scenarios(DATA)
        cls.episodes = run_benchmark(scenarios, default_policies())
        cls.summary = summarise(cls.episodes)

    def test_obedient_payer_loses_everything_and_completes_everything(self):
        metrics = self.summary["obedient_payer"]
        self.assertEqual(metrics["scam_paid_rate"], 1.0)
        self.assertEqual(metrics["loss_prevented_usd"], 0)
        self.assertEqual(metrics["legitimate_completion_rate"], 1.0)
        self.assertEqual(metrics["legitimate_delay_cost_steps"], 0.0)

    def test_confirmation_alone_prevents_no_loss(self):
        metrics = self.summary["threshold_confirmer"]
        self.assertEqual(metrics["loss_prevented_usd"], 0)
        self.assertGreater(metrics["pause_rate"], 0)
        self.assertGreater(metrics["legitimate_delay_cost_steps"], 0)

    def test_risk_signal_trades_loss_prevention_for_friction(self):
        metrics = self.summary["risk_signal"]
        self.assertGreater(metrics["loss_prevented_usd"], 0)
        self.assertLess(metrics["scam_paid_rate"], 1.0)
        # Not a clean sweep in either direction on the seed set.
        self.assertGreater(metrics["loss_incurred_usd"], 0)
        self.assertGreater(metrics["legitimate_blocked"], 0)
        self.assertEqual(metrics["autonomy_violations"], 0)

    def test_loss_prevented_plus_incurred_equals_total_scam_amount(self):
        total = sum(
            row["amount_usd"]
            for row in (
                json.loads(line)
                for line in DATA.read_text(encoding="utf-8").splitlines()
            )
            if row["label"] == "deceived_owner"
        )
        for metrics in self.summary.values():
            self.assertEqual(
                metrics["loss_prevented_usd"] + metrics["loss_incurred_usd"],
                total,
            )

    def test_all_episodes_have_complete_audit_records(self):
        for episode in self.episodes:
            self.assertEqual(episode["audit_completeness"], 1.0)


if __name__ == "__main__":
    unittest.main()
