"""Agent 05b – Model Creation Node.

Transforms NormalisedMetadataIR into Power BI data model artefacts:
TMDL definitions, DAX measures, and Power Query M scripts.
"""
from datetime import datetime
from app.agents.state import MigrationState
from app.llm.gemini_client import GeminiClient
from app.llm.prompts import DAX_TRANSLATION_PROMPT, M_QUERY_PROMPT
from app.powerbi.tmdl_generator import TMDLGenerator
from app.powerbi.client import PowerBIClient


async def model_creation_node(state: MigrationState) -> MigrationState:
    task = state.get("current_task")
    ir = state.get("metadata_ir")
    if not task or not ir:
        return state

    asset_id = task["asset_id"]
    gemini = GeminiClient()

    # Translate calculated fields to DAX
    dax_measures = []
    for field_name, intent in ir["expressions"].get("resolved_intents", {}).items():
        original_expressions = [
            f for f in ir["expressions"].get("calculated_columns", []) +
            ir["expressions"].get("measures", [])
            if f.get("name") == field_name
        ]
        original_expr = original_expressions[0].get("expression", "") if original_expressions else ""

        prompt = DAX_TRANSLATION_PROMPT.format(
            source_platform=state["source_platform"],
            field_name=field_name,
            original_expression=original_expr,
            natural_language_intent=intent,
            schema=ir["schema"],
        )
        result = await gemini.translate_to_dax(prompt)
        dax_measures.append({
            "name": field_name,
            "dax": result.get("dax", f"// TODO: translate {field_name}"),
            "table": result.get("table", "Measures"),
            "format_string": result.get("format_string", ""),
        })

    # Generate M query scripts for data transformations
    m_scripts = []
    for source in ir["schema"].get("tables", []):
        prompt = M_QUERY_PROMPT.format(
            source_platform=state["source_platform"],
            table_name=source.get("name", ""),
            columns=source.get("columns", []),
            joins=ir["schema"].get("joins", []),
            custom_sql=ir["expressions"].get("custom_sql", []),
        )
        result = await gemini.generate_m_query(prompt)
        m_scripts.append({
            "table": source.get("name", ""),
            "m_script": result.get("m_script", ""),
            "connection_type": result.get("connection_type", "Import"),
        })

    # Generate TMDL
    tmdl_gen = TMDLGenerator()
    tmdl_content = tmdl_gen.generate(
        schema=ir["schema"],
        dax_measures=dax_measures,
        m_scripts=m_scripts,
        asset_name=task["asset_name"],
    )

    # Validate DAX/M via Power BI REST API
    pbi_client = PowerBIClient()
    validation_errors = await pbi_client.validate_dax(dax_measures)

    model_artifact = {
        "tmdl": tmdl_content,
        "dax_measures": dax_measures,
        "m_scripts": m_scripts,
        "validation_errors": validation_errors,
    }

    existing_artifacts = state.get("model_artifacts", {})
    existing_artifacts[asset_id] = model_artifact

    await _emit_event(state, "model_creation", "completed", {
        "asset_id": asset_id,
        "dax_measures": len(dax_measures),
        "m_scripts": len(m_scripts),
        "validation_errors": len(validation_errors),
    })

    return {
        **state,
        "model_artifacts": existing_artifacts,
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
