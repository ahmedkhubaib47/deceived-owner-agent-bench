# Security policy

## Scope

This repository is a research benchmark, not a payment product. It
contains a sandbox ledger and synthetic scenarios only:

- No real payments are made and no payment credentials are handled.
- The code makes no network calls and reads no secrets. It runs on the
  Python standard library alone.
- All scenario names, stories, and amounts are invented. No customer,
  bank, or scam-victim data is included.
- Policies receive a restricted view with no ground-truth label. A way
  for policy code to reach the label, the annotations, or the scenario
  file through that view is a benchmark-integrity bug, because label
  leakage would invalidate every number the benchmark produces.

Do not connect this code to a real payment system. The baseline
policies are reference points for measurement, not controls suitable
for moving real money, and the risk-signal thresholds have not been
validated on real transactions.

## Supported versions

| Version | Supported |
|---|---|
| 0.1.x | Yes |

Fixes land on the latest release. There is no long-term support branch.

## Reporting a problem

- **Possible real personal data** in a scenario, or anything else that
  should not be public: email the maintainer at
  ahmedkhubaibss34@gmail.com. Do not quote the data in a public issue.
- **Code or benchmark-design problems**, including label leakage, a
  policy that can finish an episode without an audit record, or seed
  data that does not regenerate byte-identically: open an issue in
  this repository describing the file and the behaviour, with the
  smallest invented example that reproduces it.
