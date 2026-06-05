#!/usr/bin/env python3
"""
MAGMA — Multi-Agent Governance with Meta-Adaptive learning
CLI entry point.

Usage:
  python -m magma "your task"          # single query
  python -m magma                      # interactive REPL
  python -m magma -v "your task"       # verbose: show plan + per-agent outputs
  python -m magma --tag my_exp "task"  # tag run for experiment tracking
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

# ── Load .env if present ──────────────────────────────────────────────────────
_env_file = Path(__file__).parents[1] / ".env"
if _env_file.exists():
    for line in _env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, _, v = line.partition("=")
            os.environ.setdefault(k.strip(), v.strip())


# ── ANSI helpers ──────────────────────────────────────────────────────────────
def _c(code: str, t: str) -> str:
    return f"\033[{code}m{t}\033[0m" if sys.stdout.isatty() else t

BOLD   = lambda t: _c("1", t)
DIM    = lambda t: _c("2", t)
CYAN   = lambda t: _c("36", t)
GREEN  = lambda t: _c("32", t)
YELLOW = lambda t: _c("33", t)
RED    = lambda t: _c("31", t)


# ── Spinner ───────────────────────────────────────────────────────────────────
import threading

class Spinner:
    _FRAMES = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"

    def __init__(self, label: str):
        self._label = label
        self._stop = threading.Event()
        self._t = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        import time as _t
        i = 0
        while not self._stop.is_set():
            if sys.stdout.isatty():
                print(f"\r{DIM(self._FRAMES[i % len(self._FRAMES)])} {self._label}",
                      end="", flush=True)
            _t.sleep(0.1)
            i += 1

    def __enter__(self):
        self._t.start()
        return self

    def __exit__(self, *_):
        self._stop.set()
        self._t.join()
        if sys.stdout.isatty():
            print("\r" + " " * (len(self._label) + 4) + "\r", end="", flush=True)


# ── Core run ──────────────────────────────────────────────────────────────────

def run_task(task: str, verbose: bool, tag: str) -> None:
    from .agents.registry import load_registry, get_supervisor
    from .core.supervisor import Supervisor
    from .experiment.logger import ExperimentLogger

    registry = load_registry()
    supervisor_agent = get_supervisor(registry)
    supervisor = Supervisor(supervisor_agent, registry)
    logger = ExperimentLogger()

    print(BOLD(f"\n[MAGMA] Task received — supervisor: {supervisor_agent.display_name}"))

    t0 = time.time()
    with Spinner("Planning team and roles…"):
        pass  # plan is inside run()

    try:
        result = supervisor.run(task, verbose=verbose)
    except Exception as e:
        print(RED(f"\n[MAGMA] Pipeline error: {e}"))
        return

    elapsed = time.time() - t0

    if verbose:
        plan = result.get("plan", {})
        print(CYAN(f"\n{'─'*60}"))
        print(CYAN(f"[Plan] type={plan.get('task_type')}  team={plan.get('selected_agents')}"))
        print(CYAN(f"[Reasoning] {plan.get('reasoning', '')[:200]}"))
        for aid, out in result.get("outputs", {}).items():
            print(YELLOW(f"\n[{aid}] role: {out.get('role','?')}"))
            print(out.get("content", "")[:600])
        audit = result.get("audit", {})
        if audit.get("hallucination_warnings"):
            print(RED(f"\n[Hallucination warnings]"))
            for w in audit["hallucination_warnings"]:
                print(f"  ⚠ {w}")

    print(GREEN(f"\n{'═'*60}\n FINAL ANSWER\n{'═'*60}"))
    print(result.get("final_answer", "No answer generated."))
    print(DIM(f"\n[MAGMA] Done in {elapsed:.1f}s"))

    log_path = logger.log(task, result, experiment_tag=tag,
                          supervisor_id=supervisor_agent.agent_id, elapsed=elapsed)
    print(DIM(f"[MAGMA] Run logged → {log_path.name}"))


# ── CLI entry ─────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        prog="magma",
        description="MAGMA — Multi-Agent Governance with Meta-Adaptive learning",
    )
    parser.add_argument("task", nargs="*", help="Task prompt (omit for interactive loop)")
    parser.add_argument("-v", "--verbose", action="store_true",
                        help="Show team plan and per-agent outputs")
    parser.add_argument("--tag", default="default",
                        help="Experiment tag for logging (default: 'default')")
    args = parser.parse_args()

    if args.task:
        run_task(" ".join(args.task), args.verbose, args.tag)
    else:
        print(BOLD("MAGMA — Multi-Agent interactive mode"))
        print(DIM("Type your task and press Enter. Empty line or Ctrl-C to exit.\n"))
        try:
            while True:
                try:
                    task = input(BOLD("you> ")).strip()
                except EOFError:
                    break
                if not task:
                    break
                run_task(task, args.verbose, args.tag)
        except KeyboardInterrupt:
            print()


if __name__ == "__main__":
    main()
