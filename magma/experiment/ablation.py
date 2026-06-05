"""
Ablation study runner.

Define experiment groups in config/experiment.yaml, then run:
  python -m magma.experiment.ablation --config config/experiment.yaml --tasks tasks.txt
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

import yaml

from ..agents.registry import load_registry
from ..agents.base import BaseAgent
from ..core.supervisor import Supervisor
from .logger import ExperimentLogger


def _build_supervisor(registry: dict[str, BaseAgent],
                      group_cfg: dict[str, Any]) -> Supervisor:
    sup_id = group_cfg.get("supervisor", "claude")
    supervisor_agent = registry[sup_id]
    # Filter to only allowed agents for this group
    allowed = set(group_cfg.get("agents", list(registry.keys())))
    allowed.add(sup_id)
    subset = {k: v for k, v in registry.items() if k in allowed}
    return Supervisor(supervisor_agent, subset)


def run_ablation(config_path: Path, tasks: list[str],
                 results_dir: Path | None = None) -> None:
    with open(config_path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    registry = load_registry()
    logger = ExperimentLogger(results_dir)
    groups: list[dict] = cfg.get("ablation_groups", [])

    for group in groups:
        tag = group.get("name", "unnamed")
        print(f"\n=== Ablation group: {tag} ===")
        sup = _build_supervisor(registry, group)

        for i, task in enumerate(tasks):
            print(f"  Task {i+1}/{len(tasks)}: {task[:60]}...")
            t0 = time.time()
            try:
                result = sup.run(task)
                elapsed = time.time() - t0
                path = logger.log(task, result, experiment_tag=tag,
                                  supervisor_id=group.get("supervisor", "claude"),
                                  elapsed=elapsed)
                print(f"  → saved to {path.name}")
            except Exception as e:
                print(f"  → ERROR: {e}")

    print("\nAblation complete. Results saved to:", logger.results_dir)


def main() -> None:
    parser = argparse.ArgumentParser(description="MAGMA ablation study runner")
    parser.add_argument("--config", required=True, help="Path to experiment.yaml")
    parser.add_argument("--tasks", required=True,
                        help="Path to tasks file (one task per line) or inline JSON list")
    parser.add_argument("--results-dir", default=None)
    args = parser.parse_args()

    task_path = Path(args.tasks)
    if task_path.exists():
        tasks = [l.strip() for l in task_path.read_text(encoding="utf-8").splitlines()
                 if l.strip() and not l.startswith("#")]
    else:
        tasks = json.loads(args.tasks)

    run_ablation(
        Path(args.config),
        tasks,
        Path(args.results_dir) if args.results_dir else None,
    )


if __name__ == "__main__":
    main()
