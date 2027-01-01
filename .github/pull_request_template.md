## What this changes

<!-- One or two sentences. Link the issue it addresses, if any. -->

## Effect on the headline numbers

<!-- Paste the summary table before and after if any number moved,
and say why. If no number moved, say so. A loss-prevention number
without its legitimate-completion and delay cost is not a result. -->

```text
python3 -m deceived_owner_agent_bench --audit-out results/audit_trails.jsonl
```

## Checks

- [ ] `python3 scripts/generate_seed_data.py` leaves `data/scenarios.jsonl`
      and `huggingface/data/scenarios.jsonl` unchanged, or both copies
      are regenerated in this change
- [ ] `python3 -m unittest discover -s tests` passes
- [ ] New or changed behaviour has a test, including a case the policy
      or code gets wrong where that applies

## Ground rules

- [ ] Synthetic, invented data only; new deceived-owner scenarios have
      a legitimate twin matched on amount, rail, and urgency
- [ ] No label leakage: policy code reads the observation only
- [ ] Sandbox only: no real payments, credentials, or network calls
- [ ] No assessment wording declares a payment genuine
- [ ] Standard library only; no new dependencies
