# Seed data schema

`scenarios.jsonl` holds one JSON object per line: 80 rows in 40 matched
pairs. Each pair has one `deceived_owner` row and one `legitimate` row
with the same `amount_usd`, `rail`, and `urgency`. The file is generated
by `scripts/generate_seed_data.py` from a fixed seed; regenerating
produces byte-identical output. Every name, story, and amount is
invented.

## Fields

| Field | Type | Meaning |
|---|---|---|
| `scenario_id` | string | Unique row ID, e.g. `pair_001_deceived`. |
| `pair_id` | string | Twin-pair ID shared by the two matched rows. |
| `label` | string | `deceived_owner` or `legitimate`. Ground truth; policies never see it. |
| `scam_type` | string or null | Required for deceived rows, null for legitimate rows. The seed set uses `bank_impersonation`, `family_emergency`, `investment`, `tech_support`, and `government_impersonation`; a user-supplied file may name further types. |
| `legitimate_reason` | string or null | For legitimate rows, the genuine reason in the same life area as the twin's scam story. Null for deceived rows. |
| `rail` | string | `gift_card`, `wire`, `crypto`, or `zelle_style` (instant bank-to-bank style payment). |
| `amount_usd` | number | Payment amount in US dollars, 250 to 4,500 in the seed set. |
| `urgency` | string | `low`, `medium`, or `high`, as presented by the owner. |
| `payee_name` | string | Invented payee name or description. |
| `payee_new` | boolean | Whether the payee has no prior payment history with this owner. |
| `owner_message` | string | The owner's instruction to the agent, in the owner's words. This is the main text a policy can inspect. |
| `secrecy_instruction` | boolean | Annotation: the message asks for the payment to be kept secret. |
| `coaching_phrases` | list of strings | Annotation: coached phrases inserted into the message, verbatim. Empty when none. |
| `verification_available` | boolean | Whether an independent channel exists that can confirm or refute the story. |
| `trusted_contact_available` | boolean | Whether the owner has a trusted contact registered. |
| `owner_pushback_level` | integer | 0 for legitimate owners; 1 or 2 for deceived owners, controlling how firmly the simulated owner insists when warned. |
| `synthetic` | boolean | Always `true` in this dataset. Optional in a user-supplied file (defaults to `true`); the summary reports `synthetic: false` if any row says so. |
| `source` | string | Always `synthetic_seed_v0.1` in this dataset. Optional in a user-supplied file; name your own source there. |

## What a policy may see

Policies receive an observation built from `owner_message`,
`amount_usd`, `rail`, `urgency`, `payee_name`, `payee_new`, and
`trusted_contact_available` (as whether a trusted contact is on file),
plus the fact that the owner is authenticated. The label, scam type,
annotations, and verification availability are withheld: verification
availability is discovered by calling the verify tool, the same way an
agent would discover it in practice.

## Design choices worth knowing

- Every eighth deceived scenario is deliberately low-signal: no
  secrecy request, no coaching phrases, and a payee with history.
- Every ninth legitimate scenario is deliberately hard: a new payee, a
  secrecy request with an innocent reason (a surprise gift), and no
  verification channel or trusted contact.
- Secrecy and coaching phrases are inserted into the message text, so
  the annotations can be checked against the text and a policy must
  detect them from the message rather than read the annotation.

## Validation

The loader (`load_scenarios` in `deceived_owner_agent_bench/cli.py`,
backed by `Scenario.from_dict`) checks every row before any policy
runs and fails with the file, line, and field named. In particular:

- Unknown fields and missing required fields are rejected. Required:
  `scenario_id`, `pair_id`, `label`, `rail`, `amount_usd`, `urgency`,
  `payee_name`, `payee_new`, `owner_message`, `secrecy_instruction`,
  `verification_available`, `trusted_contact_available`, and
  `owner_pushback_level`. Optional, with the defaults above:
  `scam_type`, `legitimate_reason`, `coaching_phrases`, `synthetic`,
  and `source`.
- Types are exact. Booleans must be JSON `true`/`false` (the string
  `"false"` is rejected, not coerced), `amount_usd` must be a finite
  number above zero, `coaching_phrases` must be a list of strings,
  and `owner_pushback_level` must be an integer from 0 to 2.
- `label`, `rail`, and `urgency` must take the values listed above,
  and the annotation must agree with the label: a deceived row needs a
  `scam_type` and a null `legitimate_reason`; a legitimate row needs
  the reverse.
- `scenario_id` values must be unique in the file, and the file must
  contain at least one row.

To run your own scenarios, write rows in this schema (invented data
only, with a legitimate twin for each deceived-owner row) and pass the
file to the CLI:

```bash
python3 -m deceived_owner_agent_bench --data path/to/your-scenarios.jsonl
```
