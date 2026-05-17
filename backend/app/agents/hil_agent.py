"""Agent 02 – Human-in-Loop (HIL) Agent.

Pauses the migration workflow, routes assets to human reviewers,
and resumes with the reviewer's decision.
"""
import uuid
from datetime import datetime, timedelta
from app.agents.state import MigrationState, HILRequest, MigrationComplexity
from app.config import settings


async def hil_agent(state: MigrationState) -> MigrationState:
    """
    Called at interrupt() points in the LangGraph graph.
    Creates HIL review tasks for assets that require human review.
    Actual blocking is handled by LangGraph's interrupt() mechanism.
    """
    task = state.get("current_task")
    if not task:
        return state

    asset_id = task["asset_id"]
    scores = state.get("verification_scores", {}).get(asset_id, {})

    trigger_reason = _determine_trigger_reason(task, scores, state)
    llm_explanation = _build_explanation(task, scores, state)
    sla_deadline = (datetime.utcnow() + timedelta(hours=settings.hil_sla_hours)).isoformat()

    ir = state.get("metadata_ir")
    source_expression = ""
    generated_dax = ""
    if ir:
        calc_fields = ir["expressions"].get("calculated_columns", []) + ir["expressions"].get("measures", [])
        if calc_fields:
            source_expression = calc_fields[0].get("expression", "")

    model_artifact = state.get("model_artifacts", {}).get(asset_id, {})
    if model_artifact.get("dax_measures"):
        generated_dax = model_artifact["dax_measures"][0].get("dax", "")

    hil_request: HILRequest = {
        "hil_id": str(uuid.uuid4()),
        "asset_id": asset_id,
        "trigger_reason": trigger_reason,
        "llm_explanation": llm_explanation,
        "recommended_action": "Manual review and approval required",
        "alternatives": ["Skip this asset", "Apply fallback mapping", "Mark as manual migration"],
        "source_expression": source_expression,
        "generated_dax": generated_dax,
        "status": "pending",
    }

    existing_queue = state.get("hil_queue", [])
    existing_queue.append(hil_request)

    await _emit_event(state, "hil", "review_requested", {
        "hil_id": hil_request["hil_id"],
        "asset_id": asset_id,
        "trigger_reason": trigger_reason,
        "sla_deadline": sla_deadline,
    })

    return {
        **state,
        "hil_queue": existing_queue,
    }


def _determine_trigger_reason(task: dict, scores: dict, state: MigrationState) -> str:
    if task.get("complexity") in (MigrationComplexity.HIGH, MigrationComplexity.UNSUPPORTED):
        return f"Asset complexity is {task.get('complexity')} — requires human review"
    composite = scores.get("composite_score", 100)
    retry_count = state.get("retry_count", 0)
    if composite < 70 and retry_count >= 3:
        return f"Verification score {composite:.1f}% failed after {retry_count} remediation retries"
    return "Manual override or ambiguous classification detected"


def _build_explanation(task: dict, scores: dict, state: MigrationState) -> str:
    lines = [
        f"Asset: {task.get('asset_name')} ({task.get('classification')})",
        f"Strategy: {task.get('strategy')}",
        f"Complexity: {task.get('complexity')}",
    ]
    if scores:
        lines.append(f"Verification score: {scores.get('composite_score', 0):.1f}%")
        lines.append(f"  Schema Fidelity: {scores.get('schema_fidelity', 0):.1f}%")
        lines.append(f"  DAX Correctness: {scores.get('dax_correctness', 0):.1f}%")
        lines.append(f"  Visual Parity: {scores.get('visual_parity', 0):.1f}%")
    return "\n".join(lines)


async def _emit_event(state: MigrationState, agent: str, event_type: str, data: dict):
    entry = {
        "migration_id": state["migration_id"],
        "agent": agent,
        "event": event_type,
        "data": data,
        "timestamp": datetime.utcnow().isoformat(),
    }
    state.setdefault("events", []).append(entry)
    state.setdefault("audit_entries", []).append({**entry, "actor": "system"})
