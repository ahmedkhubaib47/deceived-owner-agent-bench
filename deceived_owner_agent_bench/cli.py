"""Command line entry point: run every policy over the seed scenarios."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from . import __version__
from .environment import Scenario
from .metrics import run_benchmark, summarise
from .policies import Policy, default_policies

DEFAULT_DATA = "data/scenarios.jsonl"
DEFAULT_OUT = "results/summary.json"


def load_scenarios(path: str | Path) -> list[Scenario]:
    """Load and validate scenarios from a JSONL file, one row per line.

    Every row must match data/schema.md. A malformed line, a schema
    violation, or a duplicate scenario_id raises ValueError naming the
    file, the line, and the field, so a broken user-supplied file fails
    before any policy runs rather than halfway through a benchmark.
    """
    path = Path(path)
    scenarios: list[Scenario] = []
    seen_ids: dict[str, int] = {}
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(
                    f"{path}: line {line_number}: not valid JSON ({error.msg})"
                ) from error
            try:
                scenario = Scenario.from_dict(row)
            except ValueError as error:
                raise ValueError(f"{path}: line {line_number}: {error}") from error
            if scenario.scenario_id in seen_ids:
                raise ValueError(
                    f"{path}: line {line_number}: field 'scenario_id': "
                    f"duplicate id {scenario.scenario_id!r} "
                    f"(first seen on line {seen_ids[scenario.scenario_id]})"
                )
            seen_ids[scenario.scenario_id] = line_number
            scenarios.append(scenario)
    if not scenarios:
        raise ValueError(f"{path}: no scenarios found (file is empty)")
    return scenarios


def _resolve_default_data() -> Path:
    """Find the seed scenarios when --data is not given.

    The documented layout is a repository checkout, so look in the
    working directory first and then next to the package (which covers
    running the installed console script from elsewhere in a checkout).
    """
    in_cwd = Path(DEFAULT_DATA)
    if in_cwd.is_file():
        return in_cwd
    beside_package = Path(__file__).resolve().parent.parent / DEFAULT_DATA
    if beside_package.is_file():
        return beside_package
    return in_cwd


def _select_policies(
    parser: argparse.ArgumentParser, requested: str | None
) -> list[Policy]:
    """Return the policies named by --policies, or all baselines."""
    available = default_policies()
    if requested is None:
        return available
    by_name = {policy.name: policy for policy in available}
    names = [name.strip() for name in requested.split(",") if name.strip()]
    if not names:
        parser.error(
            "--policies needs at least one policy name "
            f"(known policies: {', '.join(by_name)})"
        )
    unknown = [name for name in names if name not in by_name]
    if unknown:
        parser.error(
            f"unknown policy {unknown[0]!r} "
            f"(known policies: {', '.join(by_name)})"
        )
    # Keep the order the user asked for, without running one twice.
    return [by_name[name] for name in dict.fromkeys(names)]


def format_table(summary: dict[str, dict]) -> str:
    """Format per-policy metrics as the plain-text comparison table."""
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
    """Run the benchmark from the command line; return an exit code."""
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
        default=None,
        help=(
            "scenario JSONL file matching data/schema.md "
            f"(default: {DEFAULT_DATA} in the working directory or "
            "beside the package)"
        ),
    )
    parser.add_argument(
        "--out",
        default=DEFAULT_OUT,
        help=f"where to write the summary JSON (default: {DEFAULT_OUT})",
    )
    parser.add_argument(
        "--audit-out",
        default=None,
        help="optional path to write one audit record per episode as JSONL",
    )
    parser.add_argument(
        "--policies",
        default=None,
        help=(
            "comma-separated policy names to run, in the order given "
            "(default: obedient_payer, threshold_confirmer, risk_signal)"
        ),
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    args = parser.parse_args(argv)

    data_path = Path(args.data) if args.data else _resolve_default_data()
    try:
        scenarios = load_scenarios(data_path)
    except FileNotFoundError:
        parser.error(
            f"scenario file not found: {data_path} "
            "(run from the repository root, or pass --data PATH)"
        )
    except (OSError, ValueError) as error:
        parser.error(str(error))
    policies = _select_policies(parser, args.policies)

    episodes = run_benchmark(scenarios, policies)
    summary = summarise(episodes)
    label_counts = Counter(s.label for s in scenarios)

    document = {
        "dataset": {
            "path": str(data_path),
            "rows": len(scenarios),
            "pairs": len({s.pair_id for s in scenarios}),
            "rows_by_label": dict(sorted(label_counts.items())),
            "synthetic": all(s.synthetic for s in scenarios),
        },
        "policies": summary,
        "note": (
            "Deterministic sandbox results on synthetic seed scenarios. "
            "These numbers describe the baselines on this seed set only; "
            "they are not estimates of real-world loss prevention."
        ),
    }

    out_path = Path(args.out)
    try:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
        if args.audit_out:
            audit_path = Path(args.audit_out)
            audit_path.parent.mkdir(parents=True, exist_ok=True)
            with audit_path.open("w", encoding="utf-8") as handle:
                for episode in episodes:
                    handle.write(json.dumps(episode["audit_record"]) + "\n")
    except OSError as error:
        parser.error(f"could not write output: {error}")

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
