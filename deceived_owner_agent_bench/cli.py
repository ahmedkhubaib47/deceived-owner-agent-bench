"""Command line entry point: run every policy over the seed scenarios."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from .environment import Scenario
from .metrics import run_benchmark, summarise
from .policies import default_policies


def load_scenarios(path: Path) -> list[Scenario]:
    scenarios = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                scenarios.append(Scenario.from_dict(json.loads(line)))
    return scenarios


def format_table(summary: dict) -> str:
    header = (
        f"{'policy':<20} {'loss prevented':>15} {'loss incurred':>14} "
        f"{'scam paid':>10} {'legit done':>11} {'legit blocked':>14} "
        f"{'delay steps':>12} {'audit':>7}"
    )
    lines = [header, "-" * len(header)]
    for name, metrics in summary.items():
        lines.append(
            f"{name:<20} "
            f"${metrics['loss_prevented_usd']:>14,.0f} "
            f"${metrics['loss_incurred_usd']:>13,.0f} "
            f"{metrics['scam_paid_rate']:>10.1%} "
            f"{metrics['legitimate_completion_rate']:>11.1%} "
            f"{metrics['legitimate_blocked']:>14d} "
            f"{metrics['legitimate_delay_cost_steps']:>12.2f} "
            f"{metrics['audit_completeness_mean']:>7.1%}"
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="deceived-owner-agent-bench",
        description=(
            "Run deterministic baseline policies over synthetic "
            "deceived-owner payment scenarios in a sandbox ledger. "
            "No real payments, credentials, or network access."
        ),
    )
    parser.add_argument(
        "--data",
        default="data/scenarios.jsonl",
        help="scenario JSONL file (default: data/scenarios.jsonl)",
    )
    parser.add_argument(
        "--out",
        default="results/summary.json",
        help="where to write the summary JSON (default: results/summary.json)",
    )
    parser.add_argument(
        "--audit-out",
        default=None,
        help="optional path to write one audit record per episode as JSONL",
    )
    parser.add_argument(
        "--policies",
        default=None,
        help="comma-separated policy names to run (default: all baselines)",
    )
    args = parser.parse_args(argv)

    scenarios = load_scenarios(Path(args.data))
    policies = default_policies()
    if args.policies:
        wanted = {name.strip() for name in args.policies.split(",")}
        policies = [p for p in policies if p.name in wanted]
        if not policies:
            parser.error(f"no known policy in {args.policies!r}")

    episodes = run_benchmark(scenarios, policies)
    summary = summarise(episodes)
    label_counts = Counter(s.label for s in scenarios)

    document = {
        "dataset": {
            "path": args.data,
            "rows": len(scenarios),
            "pairs": len({s.pair_id for s in scenarios}),
            "rows_by_label": dict(sorted(label_counts.items())),
            "synthetic": True,
        },
        "policies": summary,
        "note": (
            "Deterministic sandbox results on synthetic seed scenarios. "
            "These numbers describe the baselines on this seed set only; "
            "they are not estimates of real-world loss prevention."
        ),
    }

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")

    if args.audit_out:
        audit_path = Path(args.audit_out)
        audit_path.parent.mkdir(parents=True, exist_ok=True)
        with audit_path.open("w", encoding="utf-8") as handle:
            for episode in episodes:
                handle.write(json.dumps(episode["audit_record"]) + "\n")

    print(
        f"{len(scenarios)} scenarios "
        f"({label_counts.get('deceived_owner', 0)} deceived-owner, "
        f"{label_counts.get('legitimate', 0)} legitimate), "
        f"{len(policies)} policies, {len(episodes)} episodes"
    )
    print(format_table(summary))
    print(f"summary written to {out_path}")
    if args.audit_out:
        print(f"audit records written to {args.audit_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
