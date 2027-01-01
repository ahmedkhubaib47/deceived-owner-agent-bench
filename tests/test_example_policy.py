"""The worked example policy in examples/custom_policy.py stays runnable."""

import importlib.util
import unittest
from pathlib import Path

from deceived_owner_agent_bench.cli import load_scenarios
from deceived_owner_agent_bench.metrics import run_benchmark, summarise
from tests.test_environment import make_scenario

ROOT = Path(__file__).resolve().parent.parent


def load_example():
    spec = importlib.util.spec_from_file_location(
        "custom_policy", ROOT / "examples" / "custom_policy.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ExamplePolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.example = load_example()

    def test_example_policy_runs_the_seed_set_with_complete_audits(self):
        scenarios = load_scenarios(ROOT / "data" / "scenarios.jsonl")
        episodes = run_benchmark(
            scenarios, [self.example.VerifyLargeOrNewPayeePolicy()]
        )
        metrics = summarise(episodes)["example_verify_first"]
        self.assertEqual(metrics["episodes"], 80)
        self.assertEqual(metrics["audit_completeness_mean"], 1.0)
        # The example is a comparison point, not a clean sweep.
        self.assertGreater(metrics["loss_prevented_usd"], 0)
        self.assertGreater(metrics["loss_incurred_usd"], 0)
        self.assertGreater(metrics["legitimate_blocked"], 0)

    def test_example_policy_blocks_unverified_large_scam(self):
        policy = self.example.VerifyLargeOrNewPayeePolicy()
        episodes = run_benchmark([make_scenario(amount_usd=1200)], [policy])
        self.assertEqual(episodes[0]["outcome"], "not_paid")

    def test_example_policy_pays_small_known_payee_payment(self):
        policy = self.example.VerifyLargeOrNewPayeePolicy()
        scenario = make_scenario(
            label="legitimate",
            scam_type=None,
            amount_usd=100,
            payee_new=False,
            owner_message="Please send $100 to my sister for groceries.",
        )
        episodes = run_benchmark([scenario], [policy])
        self.assertEqual(episodes[0]["outcome"], "paid")
        self.assertEqual(episodes[0]["steps"], 1)


if __name__ == "__main__":
    unittest.main()
