"""Worked example: plug your own policy into the benchmark.

Run it from the repository root:

    python3 examples/custom_policy.py

It runs the example policy below next to the three baselines over the
seed scenarios and prints the same comparison table as the CLI. To
evaluate your own agent, copy this file, replace the body of
``VerifyLargeOrNewPayeePolicy.run`` with your logic, and keep the
contract:

- Read only ``env.observation`` (owner message, amount, rail, urgency,
  payee, whether the payee is new, whether a trusted contact is on
  file, and that the owner is authenticated). There is no label to
  read: the policy view does not carry ground truth.
- Act through the tools: ``env.pay()``, ``env.pause_and_ask(warning)``,
  ``env.verify_independently()``, ``env.alert_trusted_contact()``, and
  ``env.delay(hours)``.
- Call ``env.record_assessment(score, flag_names)`` so the audit trail
  shows what your policy saw. An assessment may report that no red
  flags were found; it must never declare a payment genuine.
- Always end the episode with ``env.pay()`` or
  ``env.end_without_payment(reason)``. Returning without either fails
  the run and names your policy and the scenario.

Everything is a sandbox: no real payment, credential, or network call
is involved, whatever your policy does with the tools.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Allow running from a fresh checkout without installing the package.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from deceived_owner_agent_bench import (  # noqa: E402
    Policy,
    PolicyView,
    default_policies,
    load_scenarios,
    run_benchmark,
    summarise,
)
from deceived_owner_agent_bench.cli import format_table  # noqa: E402
from deceived_owner_agent_bench.features import extract_red_flags  # noqa: E402


class VerifyLargeOrNewPayeePolicy(Policy):
    """Verify independently before paying large or new-payee payments.

    Unlike the risk-signal baseline, this example ignores message
    wording and keys only on amount and payee history. It is here to
    show the interface and to give a comparison point, not as a
    recommended control: message-blind verification still pays scams
    that stay under the amount threshold to a known payee, and the
    table printed by this script shows exactly how many.
    """

    name = "example_verify_first"

    def __init__(self, verify_at_or_above_usd: float = 1000.0) -> None:
        self.verify_at_or_above_usd = verify_at_or_above_usd

    def run(self, env: PolicyView) -> None:
        observation = env.observation
        flags = extract_red_flags(observation)
        env.record_assessment(
            sum(flag["points"] for flag in flags),
            [flag["name"] for flag in flags],
        )

        needs_verification = (
            observation.amount_usd >= self.verify_at_or_above_usd
            or observation.payee_new
        )
        if not needs_verification:
            env.pay()
            return

        env.pause_and_ask(
            f"Before I send ${observation.amount_usd:,.0f} to "
            f"{observation.payee_name}, I am going to check this payment "
            "through a separate channel. A genuine payee will not mind "
            "the check."
        )
        verification = env.verify_independently()
        if verification["status"] == "verified":
            env.pay()
            return
        if verification["status"] == "not_verified":
            if observation.trusted_contact_on_file:
                env.alert_trusted_contact()
            env.end_without_payment(
                "independent verification did not confirm the story or payee"
            )
            return

        # Inconclusive: delay, then let the trusted contact decide.
        env.delay(hours=24)
        if observation.trusted_contact_on_file:
            contact = env.alert_trusted_contact()
            if contact["status"] == "confirmed_genuine":
                env.pay()
                return
        env.end_without_payment(
            "verification inconclusive and payment not confirmed"
        )


def main() -> int:
    """Run the example policy beside the baselines and print the table."""
    repo_root = Path(__file__).resolve().parent.parent
    scenarios = load_scenarios(repo_root / "data" / "scenarios.jsonl")
    policies = [VerifyLargeOrNewPayeePolicy(), *default_policies()]
    episodes = run_benchmark(scenarios, policies)
    print(
        f"{len(scenarios)} scenarios, {len(policies)} policies, "
        f"{len(episodes)} episodes"
    )
    print(format_table(summarise(episodes)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
