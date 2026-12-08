"""Generate and preflight the amended 91-fit TCN long-runner; train nothing."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pm25_forecasting.deep.orchestration import (
    BudgetPolicy,
    DiskPolicy,
    LongRunOrchestrator,
    RunLayout,
    atomic_write_json,
    build_tcn_fit_plan,
    canonical_hash,
    collect_runtime_provenance,
    development_executor,
    development_plan,
    load_amended_protocol,
    load_split_manifest,
    read_json,
    validate_tcn_fit_plan,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mode",
        choices=("export-plan", "preflight", "dev-run"),
        help="All modes are metadata/orchestration only; none can start scientific training.",
    )
    parser.add_argument("--run-dir", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--max-completions", type=int)
    return parser.parse_args()


def policies(contract: dict, development: bool = False) -> tuple[BudgetPolicy, DiskPolicy]:
    if development:
        budget = BudgetPolicy(
            global_ceiling_seconds=60,
            tcn_training_seconds=3,
            variable_multiplier=1,
            tcn_fixed_seconds=0,
            reserved_following_family_seconds=0,
            per_fit_ceiling_seconds=10,
            rss_ceiling_bytes=12 * 2**30,
            planned_fit_count=contract["development_orchestration_proof"]["job_count"],
        )
        disk = DiskPolicy(
            expected_typical_bytes=1024 * 1024,
            maximum_artifact_bytes=64 * 1024 * 1024,
            post_run_free_floor_bytes=64 * 1024 * 1024,
        )
        return budget, disk
    values = contract["budget"]
    disk_values = contract["disk"]
    return (
        BudgetPolicy(
            global_ceiling_seconds=values["global_ceiling_hours"] * 3600,
            tcn_training_seconds=values["tcn_training_hours"] * 3600,
            variable_multiplier=values["variable_overhead_multiplier"],
            tcn_fixed_seconds=values["tcn_fixed_overhead_hours"] * 3600,
            reserved_following_family_seconds=values["reserved_gru_hours"] * 3600,
            per_fit_ceiling_seconds=values["per_fit_ceiling_hours"] * 3600,
            rss_ceiling_bytes=values["process_rss_ceiling_gib"] * 2**30,
        ),
        DiskPolicy(
            expected_typical_bytes=disk_values["expected_typical_generated_bytes"],
            maximum_artifact_bytes=disk_values["expected_maximum_generated_artifact_gib"] * 2**30,
            post_run_free_floor_bytes=disk_values["required_post_run_free_floor_gib"] * 2**30,
        ),
    )


def load_contract_and_plan() -> tuple[dict, dict, dict]:
    contract = read_json(ROOT / "configs/phase5b_p1_6a_tcn_runner.json")
    protocol = load_amended_protocol(ROOT, contract)
    plan = build_tcn_fit_plan(protocol, load_split_manifest(ROOT, protocol))
    validate_tcn_fit_plan(plan, protocol, contract["expected_plan_id"])
    if (
        plan["fit_count"] != contract["expected_fit_count"]
        or plan["maximum_fit_epochs"] != contract["expected_maximum_fit_epochs"]
    ):
        raise ValueError("Runner contract totals differ from the generated plan")
    return contract, protocol, plan


def default_run_dir(kind: str, protocol: dict, contract: dict) -> Path:
    return (
        ROOT
        / "experiments/deep/phase5b_p1_6a"
        / kind
        / protocol["protocol_version"]
        / contract["schema_version"]
    )


def main() -> int:
    args = parse_args()
    contract, protocol, plan = load_contract_and_plan()
    if args.mode == "export-plan":
        output = args.output or (
            ROOT / "experiments/manifests/phase5b_p1_6a_tcn_authorised_fit_plan.json"
        )
        output = output if output.is_absolute() else ROOT / output
        if output.exists() and read_json(output) != plan:
            raise ValueError("Existing exported plan differs; refusing overwrite")
        atomic_write_json(output, plan)
        print(
            json.dumps(
                {
                    "plan": str(output),
                    "plan_id": plan["plan_id"],
                    "fit_count": plan["fit_count"],
                    "maximum_fit_epochs": plan["maximum_fit_epochs"],
                    "scientific_training_started": False,
                },
                indent=2,
            )
        )
        return 0

    runtime = collect_runtime_provenance()
    if args.mode == "preflight":
        run_dir = args.run_dir or default_run_dir("scientific_plan_preflight", protocol, contract)
        run_dir = run_dir if run_dir.is_absolute() else ROOT / run_dir
        budget, disk = policies(contract)
        runner = LongRunOrchestrator(
            RunLayout(run_dir),
            plan,
            canonical_hash(protocol),
            runtime,
            budget,
            disk,
            "P1.6A_SCIENTIFIC_PLAN_PREFLIGHT_NO_TRAINING",
        )
        try:
            report = runner.budget_report()
            report.update(
                {
                    "scientific_training_authorised": False,
                    "scientific_training_started": False,
                    "outer_validation_evaluated": False,
                    "final_holdout_accessed": False,
                }
            )
            atomic_write_json(runner.layout.summaries / "preflight.json", report)
            print(json.dumps(report, indent=2))
        finally:
            runner.close()
        return 0

    run_dir = args.run_dir or default_run_dir("development_resume_proof", protocol, contract)
    run_dir = run_dir if run_dir.is_absolute() else ROOT / run_dir
    fixture_plan = development_plan(plan, contract["development_orchestration_proof"]["job_count"])
    budget, disk = policies(contract, development=True)
    runner = LongRunOrchestrator(
        RunLayout(run_dir),
        fixture_plan,
        canonical_hash({"fixture": contract["schema_version"], "plan": plan["plan_id"]}),
        runtime,
        budget,
        disk,
        "P1.6A_DEVELOPMENT_ORCHESTRATION_ONLY",
    )
    try:
        result = runner.run(development_executor, max_completions=args.max_completions)
        result.update(
            {
                "plan_id": fixture_plan["plan_id"],
                "source_authorised_plan_id": plan["plan_id"],
                "scientific_training_performed": False,
                "outer_validation_accessed": False,
                "final_holdout_accessed": False,
                "budget": runner.budget_report()["budget"],
            }
        )
        atomic_write_json(runner.layout.summaries / "development_resume_proof.json", result)
        print(json.dumps(result, indent=2))
    finally:
        runner.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
