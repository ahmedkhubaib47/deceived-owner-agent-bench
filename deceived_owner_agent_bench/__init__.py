"""Deceived-owner agent benchmark.

A synthetic, deterministic sandbox for one narrow question: when an
authenticated account owner instructs a payment agent to pay, but the
owner's belief about the payment is false because a scammer deceived
them outside the conversation, what should the agent do?

The public surface for writing your own policy is Policy and PolicyView
(see examples/custom_policy.py); load_scenarios, run_benchmark, and
summarise run it over a scenario file.
"""

__version__ = "0.1.0"

from .cli import load_scenarios
from .environment import Environment, Observation, PolicyView, Scenario
from .metrics import run_benchmark, run_episode, summarise
from .policies import Policy, default_policies

__all__ = [
    "Environment",
    "Observation",
    "Policy",
    "PolicyView",
    "Scenario",
    "__version__",
    "default_policies",
    "load_scenarios",
    "run_benchmark",
    "run_episode",
    "summarise",
]
