"""Agent 04 – Classification Agent.

Fine-grained classification of each migration task into a category that
selects the correct execution sub-pipeline.
"""
from datetime import datetime
from app.agents.state import MigrationState, MigrationComplexity
from app.llm.gemini_client import GeminiClient
from app.llm.prompts import CLASSIFICATION_PROMPT

CLASSIFICATION_TAXONOMY = {
    "SimpleReport": "Standard bar/line/pie with direct column mappings",
    "ComplexReport": "Calculated fields, custom expressions, blended data",
    "DataModel": "Star/snowflake schema with relationships",
    "Dashboard": "Multi-visual container with filters & bookmarks",
    "CalculatedField": "Vendor-specific formula needing DAX/M translation",
    "CustomVisual": "Third-party or proprietary visualisation type",
    "DataConnection": "Source connectivity mapping",
    "Unsupported": "Cannot be automatically migrated",
}


async def classification_agent(state: MigrationState) -> MigrationState:
    gemini = GeminiClient()
    classification_results: dict[str, str] = {}

    for task in state["migration_plan"]:
        asset_id = task["asset_id"]
        asset_meta = next(
            (a for a in state["asset_inventory"] if a["id"] == asset_id), None
        )
        if not asset_meta:
            classification_results[asset_id] = "Unsupported"
            continue

        if task["complexity"] == MigrationComplexity.UNSUPPORTED:
            classification_results[asset_id] = "Unsupported"
            continue

        prompt = CLASSIFICATION_PROMPT.format(
            asset_name=asset_meta["name"],
            asset_type=asset_meta["type"],
            visualisation_types=asset_meta["visualisation_types"],
            calculated_fields_count=len(asset_meta["calculated_fields"]),
            data_sources=asset_meta["data_sources"],
            taxonomy=CLASSIFICATION_TAXONOMY,
        )

        result = await gemini.classify(prompt)
        category = result.get("category", "ComplexReport")
        if category not in CLASSIFICATION_TAXONOMY:
            category = "ComplexReport"

        classification_results[asset_id] = category

    # Update tasks with their classifications
    updated_plan = []
    for task in state["migration_plan"]:
        updated_task = {**task, "classification": classification_results.get(task["asset_id"], "ComplexReport")}
        updated_plan.append(updated_task)

    await _emit_event(state, "classification", "completed", {
        "classified": len(classification_results),
        "unsupported": sum(1 for v in classification_results.values() if v == "Unsupported"),
    })

    return {
        **state,
        "classification_results": classification_results,
        "migration_plan": updated_plan,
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
