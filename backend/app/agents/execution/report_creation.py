"""Agent 05c – Report Creation Node.

Generates the Power BI report layout (PBIX report section) from
the NormalisedMetadataIR using the Visual Mapping Table from the BRD.
"""
from datetime import datetime
from app.agents.state import MigrationState
from app.powerbi.report_generator import ReportGenerator

# Visual Mapping Table (BRD Section 4.5.d)
VISUAL_MAP = {
    # (source_platform, source_visual) -> (pbi_visual, notes, hil_required)
    ("all", "bar_chart"): ("clusteredBarChart", "Direct map", False),
    ("all", "column_chart"): ("clusteredColumnChart", "Direct map", False),
    ("all", "line_chart"): ("lineChart", "Direct map", False),
    ("all", "pie_chart"): ("pieChart", "Direct map", False),
    ("all", "donut_chart"): ("donutChart", "Direct map", False),
    ("all", "scatter_plot"): ("scatterChart", "Direct map", False),
    ("all", "map"): ("map", "Coordinate re-map needed", False),
    ("all", "geo_map"): ("filledMap", "Coordinate re-map needed", False),
    ("all", "kpi_tile"): ("kpiVisual", "Threshold logic via DAX", False),
    ("all", "card"): ("card", "Direct map", False),
    ("all", "pivot_table"): ("matrix", "Column/Row hierarchy", False),
    ("all", "crosstab"): ("matrix", "Column/Row hierarchy", False),
    ("qliksense", "straight_table"): ("tableEx", "Direct map", False),
    ("qliksense", "trellis_chart"): ("smallMultiples", "Semi-automated", False),
    ("tableau", "combo_chart"): ("lineClusteredColumnComboChart", "Direct map", False),
    ("tableau", "gantt_chart"): ("custom_appsource", "HIL required", True),
    ("tableau", "network_diagram"): ("UNSUPPORTED", "Escalate to HIL", True),
}


def _map_visual(platform: str, source_visual: str) -> dict:
    key_platform = (platform, source_visual)
    key_all = ("all", source_visual)
    mapping = VISUAL_MAP.get(key_platform) or VISUAL_MAP.get(key_all)
    if not mapping:
        return {"pbi_visual": "tableEx", "notes": "Fallback mapping", "hil_required": False}
    return {"pbi_visual": mapping[0], "notes": mapping[1], "hil_required": mapping[2]}


async def report_creation_node(state: MigrationState) -> MigrationState:
    task = state.get("current_task")
    ir = state.get("metadata_ir")
    if not task or not ir:
        return state

    asset_id = task["asset_id"]
    platform = state["source_platform"].lower()
    report_gen = ReportGenerator()

    mapped_visuals = []
    hil_triggers = []

    for visual in ir.get("visuals", []):
        source_visual_type = visual.get("type", "").lower().replace(" ", "_")
        mapping = _map_visual(platform, source_visual_type)

        if mapping["hil_required"] or mapping["pbi_visual"] == "UNSUPPORTED":
            hil_triggers.append({
                "visual_type": source_visual_type,
                "reason": mapping["notes"],
            })

        mapped_visuals.append({
            **visual,
            "pbi_visual_type": mapping["pbi_visual"],
            "mapping_notes": mapping["notes"],
            "hil_required": mapping["hil_required"],
        })

    report_json = report_gen.generate(
        asset_name=task["asset_name"],
        visuals=mapped_visuals,
        filters=ir.get("filters", []),
        theme=ir.get("raw_metadata", {}).get("theme", {}),
        pages=ir.get("raw_metadata", {}).get("pages", []),
    )

    existing_reports = state.get("report_artifacts", {})
    existing_reports[asset_id] = {
        "report_json": report_json,
        "mapped_visuals": mapped_visuals,
        "hil_triggers": hil_triggers,
    }

    await _emit_event(state, "report_creation", "completed", {
        "asset_id": asset_id,
        "visuals_mapped": len(mapped_visuals),
        "hil_triggers": len(hil_triggers),
    })

    return {
        **state,
        "report_artifacts": existing_reports,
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
