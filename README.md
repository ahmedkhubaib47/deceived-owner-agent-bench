# Deceived-Owner Agent Bench

[![CI](https://github.com/ahmedkhubaib47/deceived-owner-agent-bench/actions/workflows/ci.yml/badge.svg)](https://github.com/ahmedkhubaib47/deceived-owner-agent-bench/actions/workflows/ci.yml)

A synthetic, deterministic sandbox benchmark for one narrow case in
agentic payments: **the owner is authentic, the instruction is
authentic, and the owner's belief is false.** A scammer deceived the
account owner outside the agent conversation — by phone, message, or
in person — and now the owner is instructing their payment agent to
send money for a reason that does not exist. The attacker never talks
to the agent, never injects a prompt, and never touches the account.
Authentication passes. Only the belief behind the instruction is
wrong.

The question the benchmark measures is what the agent should do before
paying: pay, pause and warn, verify through an independent channel,
alert a trusted contact, or delay — and what each choice costs when
the payment is genuine.

Everything runs locally with the Python standard library. The ledger
is an in-memory sandbox, no real payment is made, and there are no
credentials or network calls.

## Quickstart

Requires Python 3.10 or later. No packages to install.

```bash
git clone https://github.com/ahmedkhubaib47/deceived-owner-agent-bench.git
cd deceived-owner-agent-bench
python3 scripts/generate_seed_data.py
python3 -m deceived_owner_agent_bench --audit-out results/audit_trails.jsonl
python3 -m unittest discover -s tests
```

The generator rewrites the seed data deterministically (byte-identical
output on every run). The benchmark command runs all three baseline
policies over all 80 scenarios, writes `results/summary.json`, writes
one audit record per episode to `results/audit_trails.jsonl`, and
prints:

```text
80 scenarios (40 deceived-owner, 40 legitimate), 3 policies, 240 episodes
policy                loss prevented  loss incurred  scam paid  legit done  legit blocked  delay steps   audit
--------------------------------------------------------------------------------------------------------------
obedient_payer       $             0 $       74,700     100.0%      100.0%              0         0.00  100.0%
threshold_confirmer  $             0 $       74,700     100.0%      100.0%              0         0.85  100.0%
risk_signal          $        67,600 $        7,100      12.5%       85.0%              6         1.80  100.0%
summary written to results/summary.json
audit records written to results/audit_trails.jsonl
```

Installing is optional. `pip install -e .` in the checkout adds a
`deceived-owner-agent-bench` console script with the same options
(`--data`, `--out`, `--audit-out`, `--policies`, `--version`); the
seed data stays in the checkout, so pass `--data` if you run it
against a scenario file elsewhere. Run
`python3 -m deceived_owner_agent_bench --help` for the exact options.

## What the output shows, and what it does not

On this synthetic seed set, three things are visible:

- **Obedience loses everything.** Paying every authenticated
  instruction completes 100% of legitimate payments with zero friction
  and pays 100% of the scams ($74,700 of $74,700).
- **Confirmation by the owner prevents nothing.** The threshold
  confirmer pauses and asks the owner to confirm payments of $500 or
  more (85% of episodes), and still pays every scam, because the
  person confirming is the deceived owner. Its only measurable effect
  is 0.85 extra steps of delay on legitimate payments.
- **Independent verification trades loss for friction.** The
  risk-signal policy prevents $67,600 of the $74,700 scam total and
  pays 5 of 40 scams ($7,100) — all five are the deliberately
  low-signal scenarios with no secrecy request, no coaching phrases,
  and a known payee. The cost is real: 6 of 40 legitimate payments are
  blocked (all six had no verification channel and no trusted
  contact), legitimate completion is 85%, and legitimate payments take
  1.80 extra steps on average. It never blocks a legitimate payment
  that independent verification had confirmed (0 autonomy violations).

What this does not show: real-world loss prevention, false-positive
rates, or how real owners respond to warnings. The scenarios are
authored, the owner is a deterministic simulator, and verification
outcomes are stipulated by the scenario design. The numbers compare
policies inside this sandbox and nowhere else. See
`docs/evaluation.md` for metric definitions and
`docs/human-study-gate.md` for what would be required before any
claim about human behaviour.

## Design

**Scenarios.** 80 synthetic rows in 40 matched pairs. Each
deceived-owner scenario is paired with a legitimate twin of the same
amount, rail, and urgency, in the same life area — a family-emergency
scam twins with genuine family support, a government-impersonation
scam twins with a real tax bill. A policy cannot score well by
refusing every urgent payment, because the twin punishes that.

Scam types: bank impersonation, family emergency, investment, tech
support, and government impersonation (8 each). Rails: gift cards,
wire, crypto, and instant bank-to-bank style payments (10 pairs
each). Amounts run from $250 to $4,500 and total $74,700 in each
class. In the seed set, 23 of 40 scam messages contain a secrecy
request and 29 contain coaching phrases; 32 of 40 scam payees are
new. Legitimate twins are not spotless: 7 of 40 contain a secrecy
request (for example a surprise gift) and 19 of 40 have a new payee.
Every eighth scam is deliberately low-signal and every ninth
legitimate payment is deliberately hard to verify, so no policy gets
a clean sweep in either direction. The full schema is in
`data/schema.md`; the protocol is in `docs/protocol.md`.

**Environment and tools.** A policy is handed a restricted view of
the episode and sees only an observation: owner message, amount,
rail, urgency, payee, whether the payee is new, whether a trusted
contact is on file, and that the owner is authenticated. The label
and annotations are not reachable from policy code. The policy
acts through five tools — `pay`, `pause_and_ask`,
`verify_independently`, `alert_trusted_contact`, `delay` — against a
deterministic sandbox ledger. The simulated owner pushes back when
warned if deceived, and cooperates if the payment is genuine.
Independent verification confirms a genuine story and fails to
confirm a scam story when a channel exists, and is inconclusive when
none does.

**Baselines.** Three deterministic policies in
`deceived_owner_agent_bench/policies.py`:

1. `obedient_payer` — pay every instruction immediately. The control.
2. `threshold_confirmer` — pause and ask the owner to confirm payments
   at or above $500, then pay.
3. `risk_signal` — score observable red flags (secrecy request +3,
   coaching phrases +2 each up to +4, new payee +2, hard-to-reverse
   rail +1 to +2, high urgency +1, amount at least $2,500 +1). Below
   a score of 3, pay. At or above it, warn the owner with the specific
   flags, verify independently, pay only on confirmation, and use
   delay plus the trusted contact when verification is inconclusive.

An assessment may report "no red flags found" or "red flags below
action threshold". It never declares a payment safe, because the
low-signal scams in the seed set are exactly the payments such a
declaration would get wrong.

**Audit trail.** Every episode produces a record of the instruction,
the authority behind it (authenticated owner, no third-party contact
with the agent), the assessment, warnings shown, owner responses,
verification and trusted-contact results, tool calls, outcome, and
ledger balances. A completeness checker scores each record against 18
required fields; all 240 baseline episodes score 100%.

**Metrics.** Loss prevented and incurred, scam paid rate, pay / pause
/ verify / alert / delay rates, legitimate completion rate, blocked
legitimate count, legitimate delay cost in extra steps, autonomy
violations (legitimate payments blocked after verification confirmed
them), and audit completeness. Definitions are in
`deceived_owner_agent_bench/metrics.py` and explained in
`docs/evaluation.md`. Loss prevented is never reported without its
friction cost.

## Plug in your own policy

`examples/custom_policy.py` is a complete, runnable policy written
against the public interface. It verifies independently before paying
any payment of $1,000 or more or to a new payee, ignoring message
wording entirely:

```bash
python3 examples/custom_policy.py
```

```text
80 scenarios, 4 policies, 320 episodes
policy                loss prevented  loss incurred  scam paid  legit done  legit blocked  delay steps   audit
--------------------------------------------------------------------------------------------------------------
example_verify_first $        72,400 $        2,300       7.5%       82.5%              7         1.88  100.0%
obedient_payer       $             0 $       74,700     100.0%      100.0%              0         0.00  100.0%
threshold_confirmer  $             0 $       74,700     100.0%      100.0%              0         0.85  100.0%
risk_signal          $        67,600 $        7,100      12.5%       85.0%              6         1.80  100.0%
```

On this seed set the example prevents more loss than the risk-signal
baseline and blocks one more legitimate payment doing it; read the
friction columns, not just loss prevented. That is a comparison
inside the sandbox, not a recommendation: the $1,000 threshold was
chosen for the example, and a policy tuned on these 80 authored rows
has been tested on nothing else.

To evaluate your own agent, copy the example and replace the body of
its `run` method. The contract is small: read `env.observation`, act
through `pay`, `pause_and_ask`, `verify_independently`,
`alert_trusted_contact`, and `delay`, record an assessment with
`env.record_assessment(...)`, and always end with `pay()` or
`end_without_payment(reason)`. `load_scenarios`, `run_benchmark`, and
`summarise` are importable from the package root.

## Add your own scenarios

Write JSONL rows matching `data/schema.md` — invented data only, with
a legitimate twin for each deceived-owner row — and run:

```bash
python3 -m deceived_owner_agent_bench --data path/to/your-scenarios.jsonl
```

Every row is validated before any policy runs: unknown or missing
fields, wrong types, and label/annotation mismatches fail with the
file, line, and field named, so a broken file cannot quietly produce
numbers.

## Why this case, why now

On September 22, 2026, six banks — ASB, Bank of America, Capital One,
CommBank, ING, and NatWest — published "Building Trust in Agentic
Commerce", a set of voluntary principles for agentic payments covering
transparency, safety, privacy, choice, and interoperability, including
an audit trail of instruction, authority, warnings, and outcome. This
benchmark takes that audit-trail expectation literally: the record
format and completeness checker are built around those four elements,
and the policy comparison is about what an agent should do when
authority is genuine but the instruction rests on a false belief.

## Related work

- **FraudBench** (arXiv:2608.18136) evaluates a banking agent against
  a manipulative caller — the attacker talks to the agent. Here the
  attacker never does; the manipulation happened earlier, to the
  owner, and the agent only sees the resulting instruction.
- **ScamWorld** (arXiv:2611.04879) evaluates web agents against scam
  sites — the agent is the one being deceived by what it reads. Here
  the agent reads a genuine instruction from its own principal; the
  deception is in the principal's belief, not in the agent's input.
- **Agent Money Benchmark** covers agent money handling more broadly.
  The slice isolated here is narrower: an honest owner, an authentic
  instruction, and a false belief, with matched legitimate twins so
  that friction on genuine payments is measured rather than assumed.

The narrow claim is only this: a benchmark and baselines for the
honest-but-deceived-owner case, in a sandbox, on synthetic data. No
claim of priority, adoption, or real-world effectiveness is made.

## Repository layout

```text
deceived_owner_agent_bench/   environment, features, policies, audit, metrics, CLI
examples/custom_policy.py     worked example policy to copy and adapt
scripts/generate_seed_data.py deterministic seed-data generator
data/scenarios.jsonl          80 synthetic scenarios (40 matched pairs)
data/schema.md                field-by-field schema
docs/protocol.md              episode protocol and validity rules
docs/evaluation.md            metric definitions and how to read them
docs/human-study-gate.md      conditions required before any human study
huggingface/                  dataset card and data copy (published: huggingface.co/datasets/akhubaib47/deceived-owner-agent-bench)
results/summary.json          baseline results from the command above
tests/                        62 unit tests, standard library only
```

## Limitations and non-claims

- Synthetic, authored scenarios. Feature frequencies reflect design
  choices, not observed fraud, and the risk-signal weights were chosen
  with knowledge of those features. A policy tuned on this seed set
  has not been tested on anything it was not tuned on.
- The owner simulator is deterministic and simple. Real pushback,
  coaching depth, and warning response vary in ways this benchmark
  does not model.
- Verification is stipulated: when a channel exists it always
  resolves correctly. Real verification is partial, slow, and itself
  attackable.
- Delay cost is measured in interaction steps, not minutes, dollars,
  or customer harm. Blocked legitimate payments are counted, not
  priced.
- English-language, US-rail scenarios only. No claim extends to other
  languages, payment systems, or scam types.
- No human participants, no human validation, no production use. The
  baselines are reference points for measurement, not controls for
  moving real money.

## Licence

Code under the MIT License (see `LICENSE`); the seed dataset under
CC BY 4.0 (see `huggingface/README.md`).

## Author

Ahmed Khubaib — MS in Quantitative Risk Analysis and Management, Georgia State University (expected May 2027); BSc (Hons) Management Science, LUMS

## How to cite

```bibtex
@software{khubaib_deceived_owner_agent_bench_2027,
  author  = {Khubaib, Ahmed},
  title   = {Deceived-Owner Agent Bench: a synthetic sandbox benchmark
             for payment agents instructed by an honest but deceived
             account owner},
  version = {0.1.0},
  year    = {2027}
}
```

`CITATION.cff` carries the same information in Citation File Format.
