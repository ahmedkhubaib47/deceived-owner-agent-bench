# Changelog

## Unreleased

- Scenario loading now validates every row against `data/schema.md`:
  unknown or missing fields, wrong types (including the string
  `"false"` where a boolean belongs), negative amounts, and
  label/annotation mismatches fail with the file, line, and field
  named, before any policy runs. Duplicate scenario IDs and empty
  files are rejected. The CLI reports a missing scenario file and an
  unknown `--policies` name as errors instead of a traceback or a
  silently shorter run, and gained `--version`.
- Policies now receive a restricted `PolicyView` (observation and
  tools only) instead of the environment, so ground truth is not
  reachable from policy code. Baseline behaviour and every headline
  number are unchanged.
- `examples/custom_policy.py`: a worked example policy that verifies
  large or new-payee payments, runnable beside the baselines.
- Issue and pull-request templates and a Code of Conduct.
- Packaging metadata completed (classifiers, project URLs,
  `MANIFEST.in`); the console script finds the seed data beside the
  package when run outside the repository root of a checkout.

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
