---
license: cc-by-4.0
task_categories:
  - text-classification
  - tabular-classification
language:
  - en
size_categories:
  - n<1K
pretty_name: Deceived-Owner Agent Bench seed scenarios
tags:
  - agentic-commerce
  - payment-fraud
  - scam-prevention
  - benchmark
  - synthetic
configs:
  - config_name: default
    data_files:
      - split: train
        path: data/scenarios.jsonl
---

# Deceived-Owner Agent Bench — seed scenarios

80 synthetic payment scenarios in 40 matched pairs, for evaluating
payment agents in one narrow case: the account owner is authentic and
the instruction is authentic, but the owner's belief about the payment
is false because a scammer deceived the owner outside the agent
conversation. The attacker never talks to the agent.

Each pair contains one `deceived_owner` scenario and one `legitimate`
twin with the same amount, rail, and urgency, so a policy cannot score
well by refusing every urgent payment. Scam types cover bank
impersonation, family emergency, investment, tech support, and
government impersonation (8 each). Rails cover gift cards, wire,
crypto, and instant bank-to-bank style payments (10 pairs each).
Amounts run from $250 to $4,500.

Every name, story, and amount is invented. No real customer data, bank
data, or scam transcripts are included. The file is generated
deterministically by `scripts/generate_seed_data.py` in the code
repository; the field-by-field schema is documented there in
`data/schema.md`.

## Intended use

- Comparing agent payment policies (pay, pause, verify independently,
  alert a trusted contact, delay) inside a sandbox, with loss
  prevented reported alongside legitimate completion, blocked
  legitimate payments, and delay cost.
- Checking audit-trail completeness for agentic payments: instruction,
  authority, warnings shown, owner response, and outcome.

## Not intended use

- Training a production fraud model. The set is small, authored, and
  synthetic; its feature distribution reflects design choices, not
  observed fraud.
- Estimating real-world loss prevention or false-positive rates.
- Labelling any real payment. An assessment may report "no red flags
  found"; nothing here declares a payment safe.

## Licensing note

Recommended split, pending the author's final decision before
publication: code under the MIT License, dataset under CC BY 4.0 as
declared above. Dataset identifier intended for publication:
`akhubaib47/deceived-owner-agent-bench`.

## Author

Ahmed Khubaib — MS in Quantitative Risk Analysis and Management,
Georgia State University (expected May 2027); BSc (Hons) Management
Science, LUMS
