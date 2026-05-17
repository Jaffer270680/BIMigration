"""Agent 05a – Metadata Extraction Node.

Extracts full semantic metadata from the source asset and transforms it
into a Normalised Intermediate Representation (IR).
"""
from datetime import datetime
from app.agents.state import MigrationState, NormalisedMetadataIR
from app.llm.gemini_client import GeminiClient
from app.llm.prompts import EXPRESSION_RESOLUTION_PROMPT


async def metadata_extraction_node(state: MigrationState) -> MigrationState:
    task = state.get("current_task")
    if not task:
        return state

    asset_id = task["asset_id"]
    asset_meta = next(
        (a for a in state["asset_inventory"] if a["id"] == asset_id), None
    )
    if not asset_meta:
        return state

    gemini = GeminiClient()
    raw = asset_meta.get("raw_metadata", {})

    # Resolve ambiguous expressions via LLM
    resolved_expressions = {}
    for field in asset_meta.get("calculated_fields", []):
        expr = field.get("expression", "")
        if expr:
            prompt = EXPRESSION_RESOLUTION_PROMPT.format(
                platform=state["source_platform"],
                expression=expr,
                context=raw,
            )
            result = await gemini.resolve_expression(prompt)
            resolved_expressions[field.get("name", "")] = result.get("natural_language", expr)

    ir: NormalisedMetadataIR = {
        "asset_id": asset_id,
        "schema": {
            "tables": raw.get("tables", []),
            "columns": raw.get("columns", []),
            "data_types": raw.get("data_types", {}),
            "relationships": raw.get("relationships", []),
            "joins": raw.get("joins", []),
        },
        "expressions": {
            "calculated_columns": raw.get("calculated_columns", []),
            "measures": raw.get("measures", []),
            "set_analysis": raw.get("set_analysis", []),
            "lod_expressions": raw.get("lod_expressions", []),
            "custom_sql": raw.get("custom_sql", []),
            "resolved_intents": resolved_expressions,
        },
        "visuals": raw.get("visual_definitions", []),
        "filters": raw.get("filters", []),
        "rls_rules": raw.get("rls_rules", []),
    }

    await _emit_event(state, "metadata_extraction", "completed", {
        "asset_id": asset_id,
        "tables": len(ir["schema"]["tables"]),
        "expressions": len(asset_meta.get("calculated_fields", [])),
        "visuals": len(ir["visuals"]),
    })

    return {
        **state,
        "metadata_ir": ir,
    }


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
