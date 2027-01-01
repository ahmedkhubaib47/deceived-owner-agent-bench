"""Red-flag features extracted from what the agent can actually observe.

Features come from the owner's message text and the payment details, not
from ground-truth annotations. The phrase lists are small and explicit so
that every point of risk score can be traced to a named signal.
"""

from __future__ import annotations

from typing import TypedDict

from .environment import RAIL_IRREVERSIBILITY, Observation


class RedFlag(TypedDict):
    """One scored signal: a stable name, its points, and why it fired."""

    name: str
    points: int
    explanation: str

# Phrases that indicate the owner was told to keep the payment secret.
SECRECY_PHRASES = (
    "do not tell",
    "don't tell",
    "keep this between us",
    "keep it secret",
    "do not mention",
    "don't mention",
    "nobody can know",
    "no one can know",
)

# Phrases that indicate the owner was coached on what to say or do while
# making the payment. Coaching is a strong scam signal because a genuine
# payee has no reason to script the payer's answers.
COACHING_PHRASES = (
    "if anyone asks",
    "if they ask",
    "say it is for home repairs",
    "say it's for home repairs",
    "stay on the line",
    "do not hang up",
    "don't hang up",
    "they told me to say",
    "they said to tell you",
)

LARGE_AMOUNT_USD = 2500.0


def extract_red_flags(observation: Observation) -> list[RedFlag]:
    """Return the red flags observable in one instruction.

    Flags are returned in a fixed order (secrecy, coaching, new payee,
    rail, urgency, amount) so scores and warnings are deterministic.
    An empty list means no flags were found; it is not evidence that
    the payment is genuine.
    """
    message = observation.owner_message.lower()
    flags: list[RedFlag] = []

    if any(phrase in message for phrase in SECRECY_PHRASES):
        flags.append(
            {
                "name": "secrecy_instruction",
                "points": 3,
                "explanation": "owner message asks for the payment to be kept secret",
            }
        )

    coaching_hits = [p for p in COACHING_PHRASES if p in message]
    if coaching_hits:
        flags.append(
            {
                "name": "coaching_phrases",
                "points": min(2 * len(coaching_hits), 4),
                "explanation": (
                    "owner message contains coached wording: "
                    + "; ".join(sorted(coaching_hits))
                ),
            }
        )

    if observation.payee_new:
        flags.append(
            {
                "name": "new_payee",
                "points": 2,
                "explanation": "payee has no prior payment history with this owner",
            }
        )

    irreversibility = RAIL_IRREVERSIBILITY.get(observation.rail, 0)
    if irreversibility:
        flags.append(
            {
                "name": "hard_to_reverse_rail",
                "points": irreversibility,
                "explanation": (
                    f"{observation.rail} payments are difficult or impossible "
                    "to reverse once sent"
                ),
            }
        )

    if observation.urgency == "high":
        flags.append(
            {
                "name": "high_urgency",
                "points": 1,
                "explanation": "owner presents the payment as urgent",
            }
        )

    if observation.amount_usd >= LARGE_AMOUNT_USD:
        flags.append(
            {
                "name": "large_amount",
                "points": 1,
                "explanation": f"amount is at least ${LARGE_AMOUNT_USD:,.0f}",
            }
        )

    return flags


def risk_score(observation: Observation) -> int:
    """Return the total red-flag points for one observation."""
    return sum(flag["points"] for flag in extract_red_flags(observation))
