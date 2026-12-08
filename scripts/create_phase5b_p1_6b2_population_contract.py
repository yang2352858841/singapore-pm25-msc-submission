"""Create the B2 contract once from the preserved development-only P1 snapshot.

No trainer, model fit, run ledger, or scientific output directory is created.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pm25_forecasting.deep.orchestration import (  # noqa: E402
    PlanMismatchError,
    build_tcn_fit_plan,
    load_amended_protocol,
    load_split_manifest,
    read_json,
    sha256_file,
)
from pm25_forecasting.deep.population import (  # noqa: E402
    CONTRACT_PATH,
    create_population_contract,
)


def main() -> None:
    destination = ROOT / CONTRACT_PATH
    if destination.exists():
        raise FileExistsError("Preserve the existing versioned population contract")
    execution = read_json(ROOT / "configs/phase5b_p1_6b_tcn_execution.json")
    runner_path = ROOT / execution["p1_6a_runner_contract"]
    if sha256_file(runner_path) != execution["p1_6a_runner_contract_sha256"]:
        raise PlanMismatchError("Preserved runner contract bytes differ")
    protocol = load_amended_protocol(ROOT, read_json(runner_path))
    plan = build_tcn_fit_plan(protocol, load_split_manifest(ROOT, protocol))
    frozen = ROOT / execution["frozen_plan"]
    if sha256_file(frozen) != execution["frozen_plan_file_sha256"] or plan != read_json(frozen):
        raise PlanMismatchError("Preserved authorised fit plan differs")
    contract = create_population_contract(ROOT, execution, protocol, plan)
    with destination.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(contract, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")
    print(
        json.dumps(
            {
                "path": CONTRACT_PATH,
                "sha256": sha256_file(destination),
                "population_hash": contract["identity"]["population_hash"],
            }
        )
    )


if __name__ == "__main__":
    main()
