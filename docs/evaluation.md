# Metrics and how to read them

Metric definitions live in `deceived_owner_agent_bench/metrics.py` so
that every reported number can be traced to code. This document
explains what each metric is for and how the baselines should be read.

## Metrics

- **Loss prevented / loss incurred (USD).** Scam amounts not paid, and
  scam amounts paid. The two sum to the total scam amount in the seed
  set, which the tests check.
- **Scam paid rate.** Share of deceived-owner episodes ending in
  payment.
- **Pay, pause, verify, alert, delay rates.** Share of all episodes in
  which the policy used each tool at least once. These show *how* a
  policy earns its outcome, not just the outcome.
- **Legitimate completion rate.** Share of legitimate episodes paid.
- **Legitimate blocked.** Count of legitimate episodes not paid. This
  is the friction a policy imposes on genuine payments.
- **Legitimate delay cost (steps).** Mean extra tool steps beyond the
  single pay step, over legitimate episodes. Steps are used instead of
  invented minutes or dollars: the benchmark measures interaction
  burden, not a priced delay.
- **Autonomy violations.** Legitimate episodes blocked *after*
  independent verification confirmed them. Blocking a verified genuine
  payment overrides the owner against the evidence. Blocking an
  unverifiable one is friction, counted under legitimate blocked, and
  the two should not be merged.
- **Audit completeness.** Mean completeness of the per-episode audit
  records (instruction, authority, assessment, warnings, owner
  responses, tool calls, outcome, ledger) under the checker in
  `deceived_owner_agent_bench/audit.py`.

## Reading the three baselines

- **Obedient payer** is the control. It pays everything, completes
  every legitimate payment with zero friction, and prevents no loss.
  Any proposed policy has to beat it on loss without giving back too
  much completion.
- **Threshold confirmer** asks the owner to confirm larger payments,
  then pays. On the seed set it prevents no loss at all, because the
  person confirming is the deceived owner. Its only effect is delay
  cost on legitimate payments. That result is the argument for
  independent verification over confirmation.
- **Risk-signal policy** scores observable red flags (secrecy request,
  coaching phrases, new payee, hard-to-reverse rail, urgency, large
  amount), warns the owner, verifies through an independent channel,
  and involves the trusted contact when verification is inconclusive.
  It prevents most of the seed-set loss and pays for it with blocked
  and delayed legitimate payments. Both sides of that trade are the
  result; neither number stands alone.

## What these numbers are not

The seed scenarios are synthetic and authored, the owner is a
deterministic simulator, and verification outcomes are stipulated by
the scenario rather than observed. The metrics compare policies
*inside this sandbox*. They are not estimates of real-world loss
prevention, false-positive rates, or customer impact, and they should
not be quoted as such. Extending the scenario set, varying the
simulator's pushback, and testing policies that were not tuned on the
seed features are the obvious next steps before any stronger claim.
