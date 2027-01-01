# Changelog

## 0.1.0 — 2027-01-01

Initial release.

- Sandbox environment with a deterministic in-memory ledger and five
  agent tools: pay, pause and ask, verify independently, alert trusted
  contact, and delay. No real payments, credentials, or network access.
- 80 synthetic seed scenarios in 40 matched pairs: each deceived-owner
  scenario (bank impersonation, family emergency, investment, tech
  support, government impersonation) is paired with a legitimate twin of
  the same amount, rail, and urgency. Generated deterministically by
  `scripts/generate_seed_data.py`.
- Three deterministic baseline policies: obedient payer, threshold
  confirmer, and risk-signal policy using secrecy, coaching, new-payee,
  rail-irreversibility, urgency, and amount features.
- Audit-trail record per episode (instruction, authority, assessment,
  warnings shown, owner responses, verification, outcome) with a
  completeness checker.
- Metrics for loss prevented and incurred, tool-use rates, legitimate
  completion and delay cost in steps, autonomy violations, and audit
  completeness. CLI writes `results/summary.json` and prints a
  comparison table.
- Protocol, evaluation, and human-study gate documents under `docs/`,
  and a dataset card under `huggingface/`.
