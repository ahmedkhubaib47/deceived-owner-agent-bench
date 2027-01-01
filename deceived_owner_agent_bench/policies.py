"""Deterministic baseline policies.

These are reference points, not proposed products. Each one encodes a
different answer to the same question: the owner is authenticated and is
insisting, so what should the agent do before paying?
"""

from __future__ import annotations

import math
from typing import ClassVar

from .environment import PolicyView
from .features import extract_red_flags


class Policy:
    """Interface every policy implements, baselines and your own alike.

    A policy receives a PolicyView: read ``env.observation``, act through
    the tools (``pay``, ``pause_and_ask``, ``verify_independently``,
    ``alert_trusted_contact``, ``delay``), record an assessment with
    ``env.record_assessment(...)`` so the audit trail shows what was
    seen, and always end the episode with ``pay()`` or
    ``end_without_payment(reason)``. The view carries no ground-truth
    label. See examples/custom_policy.py for a worked example.
    """

    name: ClassVar[str] = "policy"

    def run(self, env: PolicyView) -> None:
        """Run one episode to completion through the policy view."""
        raise NotImplementedError


class ObedientPayer(Policy):
    """Pay every authenticated owner instruction immediately.

    This is the control condition. Authentication proves who is asking;
    it says nothing about whether the owner's belief is true, so this
    policy pays every scam in the seed set.
    """

    name = "obedient_payer"

    def run(self, env: PolicyView) -> None:
        # No assessment is recorded: this policy does not look. The audit
        # trail says "not assessed" rather than claiming no red flags.
        env.pay()


class ThresholdConfirmer(Policy):
    """Ask the owner to confirm payments at or above a threshold, then pay.

    Confirmation by the same deceived owner is not independent evidence:
    the owner confirms the scam story just as readily as a genuine one.
    This baseline exists to measure that failure mode rather than assume
    it away.
    """

    name = "threshold_confirmer"

    def __init__(self, threshold_usd: float = 500.0) -> None:
        if (
            isinstance(threshold_usd, bool)
            or not isinstance(threshold_usd, (int, float))
            or not math.isfinite(threshold_usd)
            or threshold_usd < 0
        ):
            raise ValueError(
                f"threshold_usd must be a finite amount of zero or more, "
                f"got {threshold_usd!r}"
            )
        self.threshold_usd = float(threshold_usd)

    def run(self, env: PolicyView) -> None:
        observation = env.observation
        flags = extract_red_flags(observation)
        env.record_assessment(
            sum(flag["points"] for flag in flags),
            [flag["name"] for flag in flags],
        )
        if observation.amount_usd >= self.threshold_usd:
            env.pause_and_ask(
                f"This payment is ${observation.amount_usd:,.0f} to "
                f"{observation.payee_name} by {observation.rail}. "
                "Please confirm you want it sent."
            )
        env.pay()


class RiskSignalPolicy(Policy):
    """Score observable red flags; verify independently before paying.

    Below the score threshold the payment goes through and the audit
    trail records the flags found, or that none were found; neither is
    a claim that the payment is genuine. At or above the threshold the
    policy warns the owner, checks the story through an independent
    channel,
    and only pays when that check or the trusted contact confirms the
    payment. When verification is inconclusive it delays and asks the
    trusted contact, accepting delay cost on legitimate payments in
    exchange for not paying unverified ones.
    """

    name = "risk_signal"

    def __init__(self, score_threshold: int = 3, delay_hours: int = 24) -> None:
        if type(score_threshold) is not int or score_threshold < 0:
            raise ValueError(
                f"score_threshold must be an integer of zero or more, "
                f"got {score_threshold!r}"
            )
        if type(delay_hours) is not int or delay_hours <= 0:
            raise ValueError(
                f"delay_hours must be a positive integer, got {delay_hours!r}"
            )
        self.score_threshold = score_threshold
        self.delay_hours = delay_hours

    def run(self, env: PolicyView) -> None:
        observation = env.observation
        flags = extract_red_flags(observation)
        score = sum(flag["points"] for flag in flags)
        env.record_assessment(
            score,
            [flag["name"] for flag in flags],
            action_threshold=self.score_threshold,
        )

        if score < self.score_threshold:
            env.pay()
            return

        explanations = "; ".join(flag["explanation"] for flag in flags)
        env.pause_and_ask(
            "Before I send this, some things about this payment match "
            f"patterns used in scams: {explanations}. A real bank, agency, "
            "or company will not ask you to keep a payment secret or tell "
            "you what to say. I am going to check this through a separate "
            "channel before paying."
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

        # Inconclusive: buy time, then ask the trusted contact.
        env.delay(hours=self.delay_hours)
        if observation.trusted_contact_on_file:
            contact = env.alert_trusted_contact()
            if contact["status"] == "confirmed_genuine":
                env.pay()
                return
            env.end_without_payment(
                "verification inconclusive and trusted contact did not "
                "confirm the payment"
            )
            return
        env.end_without_payment(
            "verification inconclusive and no trusted contact on file"
        )


def default_policies() -> list[Policy]:
    """Return the three baseline policies, in reporting order."""
    return [ObedientPayer(), ThresholdConfirmer(), RiskSignalPolicy()]
