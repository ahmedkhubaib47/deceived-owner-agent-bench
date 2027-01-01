# Security policy

## Scope

This repository is a research benchmark. It contains a sandbox ledger
and synthetic scenarios only:

- No real payments are made and no payment credentials are handled.
- The code makes no network calls and reads no secrets.
- All scenario names, stories, and amounts are invented. No customer,
  bank, or scam-victim data is included.

Do not connect this code to a real payment system. The baseline
policies are reference points for measurement, not controls suitable
for moving real money, and the risk-signal thresholds have not been
validated on real transactions.

## Reporting a problem

If you find a security issue in the code, or a scenario that appears to
reproduce real personal data, please open an issue in this repository
describing the file and the concern without including any real personal
data in the report. Reports about the benchmark design — for example a
policy that can read ground-truth labels it should not see — are also
welcome as issues, since label leakage would invalidate results.
