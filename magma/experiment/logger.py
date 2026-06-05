"""Structured experiment logger — records every MAGMA run for ablation analysis."""
from __future__ import annotations

import json
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any


class ExperimentLogger:
    def __init__(self, results_dir: Path | None = None):
        if results_dir is None:
            results_dir = Path(__file__).parents[2] / "results"
        self.results_dir = Path(results_dir)
        self.results_dir.mkdir(parents=True, exist_ok=True)

    def log(
        self,
        task: str,
        run_result: dict[str, Any],
        experiment_tag: str = "default",
        supervisor_id: str = "claude",
        elapsed: float = 0.0,
        user_score: int | None = None,
    ) -> Path:
        record = {
            "timestamp": datetime.utcnow().isoformat(timespec="seconds") + "Z",
            "experiment_tag": experiment_tag,
            "supervisor": supervisor_id,
            "elapsed_seconds": round(elapsed, 2),
            "user_score": user_score,
            "task": task,
            "task_type": run_result.get("plan", {}).get("task_type", "unknown"),
            "team": run_result.get("plan", {}).get("selected_agents", []),
            "roles": run_result.get("plan", {}).get("roles", {}),
            "agent_outputs": run_result.get("outputs", {}),
            "audit": run_result.get("audit", {}),
            "final_answer": run_result.get("final_answer", ""),
        }
        fname = self.results_dir / f"{experiment_tag}_{int(time.time())}.json"
        with open(fname, "w", encoding="utf-8") as f:
            json.dump(record, f, ensure_ascii=False, indent=2)
        return fname

    def load_all(self, experiment_tag: str | None = None) -> list[dict]:
        records = []
        for p in sorted(self.results_dir.glob("*.json")):
            try:
                with open(p, encoding="utf-8") as f:
                    r = json.load(f)
                if experiment_tag is None or r.get("experiment_tag") == experiment_tag:
                    records.append(r)
            except Exception:
                pass
        return records
