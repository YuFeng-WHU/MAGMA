"""
Supervisor: the manager of the MAGMA pipeline.

Responsibilities:
  1. Analyze task + select optimal team
  2. Assign roles to selected agents
  3. Audit outputs — detect hallucinations, flag conflicts
  4. Request revisions (up to MAX_REVISION_ROUNDS)
  5. Synthesize final answer from approved outputs
"""
from __future__ import annotations

import json
import re
from typing import Any

from ..agents.base import AgentOutput, BaseAgent

MAX_REVISION_ROUNDS = 2

# ── Prompt templates ──────────────────────────────────────────────────────────

_TEAM_AND_ROLES_PROMPT = """\
You are the SUPERVISOR of a multi-agent AI team called MAGMA.
Your job right now: analyse the task and decide (a) which agents to deploy and (b) what role each plays.

## Available agents and their capability profiles
{agent_profiles}

## Hard restrictions (never violate these)
{restrictions}

## Task
{task}

## Instructions
- Select the minimal effective team. Not every task needs all agents.
- The configured Supervisor is ALWAYS included.
- Assign each selected agent a specific, non-overlapping role.
- Obey every hard restriction and task_type_whitelist entry.
- Prefer agents with the best capability scores for the task type.
- Think step by step, then return ONLY valid JSON in this exact shape:

{{
  "reasoning": "short explanation of team selection logic",
  "task_type": "one of: code | analysis | writing | math | chinese | mixed",
  "selected_agents": ["agent_id", ...],
  "roles": {{
    "agent_id": "specific role description",
    ...
  }}
}}
"""

_EXECUTION_PROMPT = """\
You are part of a multi-agent team called MAGMA.
Your assigned role for this task: **{role}**

## Task
{task}

## Output requirements
You MUST structure your response as JSON:
{{
  "content": "your full response here",
  "confidence": "high | medium | low",
  "basis": "reasoning | code | reference | inference",
  "uncertainty_flags": ["list anything you are not sure about"]
}}

Rules:
- If you are uncertain about a fact, put it in uncertainty_flags — do NOT state it as fact.
- Do not fabricate citations, statistics, or code outputs.
- Stay strictly within your assigned role: {role}
"""

_AUDIT_PROMPT = """\
You are the SUPERVISOR and quality auditor of the MAGMA multi-agent team.

## Original task
{task}

## Agent outputs to audit
{outputs}

## Your audit duties
1. For each output, check:
   - Factual consistency across agents (flag claims made by only ONE agent)
   - Hallucination risk (vague, unverifiable, or internally contradictory statements)
   - Role adherence (did the agent stay in their lane?)
2. Mark each output: APPROVED | NEEDS_REVISION | REJECTED
3. For NEEDS_REVISION: write a precise correction instruction.

Return ONLY valid JSON:
{{
  "audit": {{
    "agent_id": {{
      "status": "APPROVED | NEEDS_REVISION | REJECTED",
      "issues": ["issue 1", ...],
      "revision_instruction": "what to fix (empty if APPROVED or REJECTED)"
    }}
  }},
  "cross_agent_conflicts": ["description of any cross-agent contradictions"],
  "hallucination_warnings": ["any high-risk claims to drop from synthesis"]
}}
"""

_REVISION_PROMPT = """\
Your previous output was reviewed by the MAGMA Supervisor and needs revision.

## Original task
{task}

## Your previous output
{previous_output}

## Supervisor's correction instruction
{instruction}

Please provide a corrected response. Use the same JSON format as before:
{{
  "content": "corrected response",
  "confidence": "high | medium | low",
  "basis": "reasoning | code | reference | inference",
  "uncertainty_flags": [...]
}}
"""

_SYNTHESIS_PROMPT = """\
You are the SUPERVISOR of MAGMA. You have audited all agent outputs and must now write the final answer.

## Original task
{task}

## Approved agent contributions
{approved_outputs}

## Hallucination warnings (do NOT include these)
{warnings}

## Instructions
- Synthesize the approved contributions into one unified, high-quality response.
- Resolve any remaining minor conflicts by choosing the better-reasoned argument.
- Do not add new facts not present in the approved outputs.
- Write for the user directly — no preamble about agents or process.
- Quality over length.
"""


# ── Helpers ───────────────────────────────────────────────────────────────────

def _extract_json(text: str) -> dict:
    """Extract first JSON object from text, even if wrapped in markdown."""
    # Try direct parse first
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # Strip markdown code fences
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if m:
        try:
            return json.loads(m.group(1))
        except json.JSONDecodeError:
            pass
    # Find first { ... } block
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if m:
        try:
            return json.loads(m.group(0))
        except json.JSONDecodeError:
            pass
    return {}


def _agent_profiles_text(agents: dict[str, BaseAgent]) -> str:
    lines = []
    for aid, agent in agents.items():
        caps = ", ".join(f"{k}={v:.2f}" for k, v in agent.capabilities.items())
        restrictions = ", ".join(agent.hard_restrictions) or "none"
        lines.append(
            f"- {aid} ({agent.display_name}): capabilities=[{caps}] "
            f"restrictions=[{restrictions}] supervisor_eligible={agent.allowed_as_supervisor}"
        )
    return "\n".join(lines)


def _restrictions_text(agents: dict[str, BaseAgent]) -> str:
    lines = []
    for aid, agent in agents.items():
        if agent.hard_restrictions:
            lines.append(f"- {aid}: {', '.join(agent.hard_restrictions)}")
        if agent.task_type_whitelist:
            lines.append(f"- {aid}: only allowed for task types: {', '.join(agent.task_type_whitelist)}")
    return "\n".join(lines) if lines else "No hard restrictions."


# ── Main Supervisor class ─────────────────────────────────────────────────────

class Supervisor:
    def __init__(self, supervisor_agent: BaseAgent, all_agents: dict[str, BaseAgent]):
        self.sup = supervisor_agent
        self.all_agents = all_agents

    # ── Phase 1: Team selection + role assignment ──────────────────────────

    def plan(self, task: str) -> dict[str, Any]:
        """Returns {"task_type", "selected_agents", "roles", "reasoning"}."""
        prompt = _TEAM_AND_ROLES_PROMPT.format(
            agent_profiles=_agent_profiles_text(self.all_agents),
            restrictions=_restrictions_text(self.all_agents),
            task=task,
        )
        out = self.sup.call(prompt)
        if not out.ok:
            raise RuntimeError(f"Supervisor planning failed: {out.error}")
        plan = _extract_json(out.content)
        if not plan or "roles" not in plan:
            raise RuntimeError(f"Supervisor returned unparseable plan:\n{out.content[:400]}")
        # Enforce: supervisor always in team
        sup_id = self.sup.agent_id
        if sup_id not in plan.get("selected_agents", []):
            plan.setdefault("selected_agents", []).append(sup_id)
        # Enforce DeepSeek code-only restriction
        if "deepseek" in plan.get("selected_agents", []):
            task_type = plan.get("task_type", "")
            ds_cfg = self.all_agents.get("deepseek")
            if ds_cfg and not ds_cfg.can_handle_task_type(task_type):
                plan["selected_agents"].remove("deepseek")
                plan.get("roles", {}).pop("deepseek", None)
        return plan

    # ── Phase 2: Execution ──────────────────────────────────────────────────

    def execute(self, task: str, roles: dict[str, str],
                selected_ids: list[str]) -> dict[str, AgentOutput]:
        """Run all selected (non-supervisor) agents in parallel."""
        from concurrent.futures import ThreadPoolExecutor

        worker_ids = [aid for aid in selected_ids if aid != self.sup.agent_id]

        # If supervisor is the only selected agent, it handles the task directly
        if not worker_ids:
            sup_role = roles.get(self.sup.agent_id, "sole executor")
            prompt = _EXECUTION_PROMPT.format(role=sup_role, task=task)
            out = self.sup.call(prompt)
            out.role = sup_role
            parsed = _extract_json(out.content)
            if parsed and "content" in parsed:
                out.content = parsed["content"]
                out.confidence = parsed.get("confidence", out.confidence)
                out.basis = parsed.get("basis", out.basis)
                out.uncertainty_flags = parsed.get("uncertainty_flags", [])
            return {self.sup.agent_id: out}

        results: dict[str, AgentOutput] = {}

        def _run(aid: str) -> tuple[str, AgentOutput]:
            agent = self.all_agents[aid]
            role = roles.get(aid, "general contributor")
            prompt = _EXECUTION_PROMPT.format(role=role, task=task)
            out = agent.call(prompt)
            out.role = role
            parsed = _extract_json(out.content)
            if parsed and "content" in parsed:
                out.content = parsed["content"]
                out.confidence = parsed.get("confidence", out.confidence)
                out.basis = parsed.get("basis", out.basis)
                out.uncertainty_flags = parsed.get("uncertainty_flags", [])
            return aid, out

        with ThreadPoolExecutor(max_workers=len(worker_ids)) as ex:
            futures = [ex.submit(_run, aid) for aid in worker_ids]
            for f in futures:
                aid, out = f.result()
                results[aid] = out

        return results

    # ── Phase 3: Audit ──────────────────────────────────────────────────────

    def audit(self, task: str,
              outputs: dict[str, AgentOutput]) -> dict[str, Any]:
        """Returns audit JSON with per-agent status and warnings."""
        outputs_text = "\n\n".join(
            f"### {aid} (role: {out.role})\n"
            f"confidence: {out.confidence} | basis: {out.basis}\n"
            f"uncertainty_flags: {out.uncertainty_flags}\n"
            f"content:\n{out.content}"
            for aid, out in outputs.items() if out.ok
        )
        if not outputs_text:
            return {"audit": {}, "cross_agent_conflicts": [], "hallucination_warnings": []}
        prompt = _AUDIT_PROMPT.format(task=task, outputs=outputs_text)
        out = self.sup.call(prompt)
        if not out.ok:
            # Fallback: approve all
            return {
                "audit": {aid: {"status": "APPROVED", "issues": [], "revision_instruction": ""}
                          for aid in outputs},
                "cross_agent_conflicts": [],
                "hallucination_warnings": [],
            }
        return _extract_json(out.content) or {
            "audit": {aid: {"status": "APPROVED", "issues": [], "revision_instruction": ""}
                      for aid in outputs},
            "cross_agent_conflicts": [],
            "hallucination_warnings": [],
        }

    # ── Phase 3b: Revision loop ─────────────────────────────────────────────

    def revise(self, task: str, outputs: dict[str, AgentOutput],
               audit_result: dict[str, Any]) -> dict[str, AgentOutput]:
        """Ask agents to revise flagged outputs. Returns updated outputs dict."""
        audit_map: dict[str, dict] = audit_result.get("audit", {})
        for aid, verdict in audit_map.items():
            if verdict.get("status") != "NEEDS_REVISION":
                continue
            instruction = verdict.get("revision_instruction", "")
            if not instruction or aid not in outputs:
                continue
            agent = self.all_agents.get(aid)
            if agent is None:
                continue
            prev = outputs[aid].content
            prompt = _REVISION_PROMPT.format(
                task=task, previous_output=prev, instruction=instruction
            )
            new_out = agent.call(prompt)
            if new_out.ok:
                parsed = _extract_json(new_out.content)
                if parsed and "content" in parsed:
                    new_out.content = parsed["content"]
                    new_out.confidence = parsed.get("confidence", new_out.confidence)
                    new_out.uncertainty_flags = parsed.get("uncertainty_flags", [])
                new_out.role = outputs[aid].role
                outputs[aid] = new_out
        return outputs

    # ── Phase 4: Synthesis ──────────────────────────────────────────────────

    def synthesize(self, task: str, outputs: dict[str, AgentOutput],
                   audit_result: dict[str, Any]) -> str:
        audit_map = audit_result.get("audit", {})
        warnings = audit_result.get("hallucination_warnings", [])

        approved_parts = []
        for aid, out in outputs.items():
            status = audit_map.get(aid, {}).get("status", "APPROVED")
            if status == "REJECTED":
                continue
            approved_parts.append(
                f"[{aid} — {out.role}]\n{out.content}"
            )

        if not approved_parts:
            return "All agent outputs were rejected during audit. Unable to synthesize."

        prompt = _SYNTHESIS_PROMPT.format(
            task=task,
            approved_outputs="\n\n---\n\n".join(approved_parts),
            warnings="\n".join(f"- {w}" for w in warnings) or "None",
        )
        out = self.sup.call(prompt)
        return out.content if out.ok else "Synthesis failed."

    # ── Full pipeline ────────────────────────────────────────────────────────

    def run(self, task: str, verbose: bool = False) -> dict[str, Any]:
        """
        Execute full MAGMA pipeline.
        Returns dict with keys: plan, outputs, audit, synthesis, final_answer
        """
        # Phase 1
        plan = self.plan(task)
        if verbose:
            print(f"\n[Plan] task_type={plan.get('task_type')}  "
                  f"team={plan.get('selected_agents')}  "
                  f"reasoning={plan.get('reasoning','')[:120]}")

        selected_ids: list[str] = plan.get("selected_agents", [])
        roles: dict[str, str] = plan.get("roles", {})

        # Phase 2
        outputs = self.execute(task, roles, selected_ids)
        if verbose:
            for aid, out in outputs.items():
                status = "ok" if out.ok else f"ERROR: {out.error}"
                print(f"  [{aid}] {status}")

        # Phase 3 — audit + revision loop
        audit_result = self.audit(task, outputs)
        for _ in range(MAX_REVISION_ROUNDS):
            needs_revision = any(
                v.get("status") == "NEEDS_REVISION"
                for v in audit_result.get("audit", {}).values()
            )
            if not needs_revision:
                break
            outputs = self.revise(task, outputs, audit_result)
            audit_result = self.audit(task, outputs)

        # Phase 4
        final_answer = self.synthesize(task, outputs, audit_result)

        return {
            "plan": plan,
            "outputs": {aid: {"role": o.role, "content": o.content,
                               "confidence": o.confidence, "error": o.error}
                        for aid, o in outputs.items()},
            "audit": audit_result,
            "final_answer": final_answer,
        }
