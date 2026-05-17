"""Agent 07 – Remediation Agent.

Analyses Verification failure reports and applies targeted fixes before
triggering a re-verification cycle.
"""
from datetime import datetime
from app.agents.state import MigrationState, RemediationAction
from app.llm.gemini_client import GeminiClient
from app.llm.prompts import DAX_FIX_PROMPT, SCHEMA_FIX_PROMPT


async def remediation_agent(state: MigrationState) -> MigrationState:
    task = state.get("current_task")
    ir = state.get("metadata_ir")
    if not task or not ir:
        return state

    asset_id = task["asset_id"]
    scores = state.get("verification_scores", {}).get(asset_id, {})
    gemini = GeminiClient()
    actions: list[RemediationAction] = []

    model_artifact = state.get("model_artifacts", {}).get(asset_id, {})
    report_artifact = state.get("report_artifacts", {}).get(asset_id, {})

    # DAX Fix
    if scores.get("dax_correctness", 100) < 95:
        errors = model_artifact.get("validation_errors", [])
        for err in errors:
            prompt = DAX_FIX_PROMPT.format(
                failed_dax=err.get("expression", ""),
                error_message=err.get("message", ""),
                schema=ir["schema"],
            )
            result = await gemini.fix_dax(prompt)
            corrected = result.get("corrected_dax", "")

            before = err.get("expression", "")
            _patch_dax_in_artifact(model_artifact, err.get("name", ""), corrected)

            actions.append(RemediationAction(
                action_type="DAXFix",
                asset_id=asset_id,
                description=f"Fixed DAX for {err.get('name', 'unknown')}",
                before_artifact=before,
                after_artifact=corrected,
                score_delta=5.0,
                timestamp=datetime.utcnow().isoformat(),
            ))

    # Schema Fix
    if scores.get("schema_fidelity", 100) < 95:
        prompt = SCHEMA_FIX_PROMPT.format(
            source_schema=ir["schema"],
            model_artifact=model_artifact,
        )
        result = await gemini.fix_schema(prompt)
        if result.get("remapped_columns"):
            actions.append(RemediationAction(
                action_type="SchemaFix",
                asset_id=asset_id,
                description="Re-mapped unmapped columns via semantic matching",
                before_artifact=str(model_artifact.get("tmdl_columns", [])),
                after_artifact=str(result.get("remapped_columns", [])),
                score_delta=8.0,
                timestamp=datetime.utcnow().isoformat(),
            ))

    # Visual Fix
    if scores.get("visual_parity", 100) < 90:
        for visual in report_artifact.get("mapped_visuals", []):
            if visual.get("pbi_visual_type") == "UNSUPPORTED":
                visual["pbi_visual_type"] = "tableEx"
                visual["mapping_notes"] = "Fallback to table visual during remediation"
                actions.append(RemediationAction(
                    action_type="VisualFix",
                    asset_id=asset_id,
                    description=f"Replaced UNSUPPORTED visual with tableEx",
                    before_artifact="UNSUPPORTED",
                    after_artifact="tableEx",
                    score_delta=5.0,
                    timestamp=datetime.utcnow().isoformat(),
                ))

    existing_log = state.get("remediation_log", [])
    existing_log.extend(actions)

    # Increment retry counter so verification_router can halt if max reached
    retry_count = state.get("retry_count", 0) + 1

    await _emit_event(state, "remediation", "completed", {
        "asset_id": asset_id,
        "actions_taken": len(actions),
        "retry_count": retry_count,
    })

    return {
        **state,
        "remediation_log": existing_log,
        "retry_count": retry_count,
        "model_artifacts": {**state.get("model_artifacts", {}), asset_id: model_artifact},
        "report_artifacts": {**state.get("report_artifacts", {}), asset_id: report_artifact},
    }


def _patch_dax_in_artifact(model_artifact: dict, measure_name: str, corrected_dax: str):
    for measure in model_artifact.get("dax_measures", []):
        if measure.get("name") == measure_name:
            measure["dax"] = corrected_dax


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
