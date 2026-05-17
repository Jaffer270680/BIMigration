"""Agent 01 – Assessment Agent.

Connects to the source BI platform, discovers all assets, scores complexity,
and produces a structured AssessmentInventory.
"""
import uuid
import asyncio
from datetime import datetime
from typing import Any

from app.agents.state import (
    MigrationState, AssetInventoryItem, MigrationComplexity, SourcePlatform
)
from app.connectors.qliksense import QlikSenseConnector
from app.connectors.cognos import CognosConnector
from app.connectors.tableau import TableauConnector
from app.llm.gemini_client import GeminiClient


_CONNECTOR_MAP = {
    SourcePlatform.QLIKSENSE: QlikSenseConnector,
    SourcePlatform.COGNOS: CognosConnector,
    SourcePlatform.TABLEAU: TableauConnector,
}

_COMPLEXITY_RULES = {
    "calculated_field_count": {5: MigrationComplexity.MEDIUM, 15: MigrationComplexity.HIGH},
    "visual_type_unsupported": MigrationComplexity.UNSUPPORTED,
    "blended_data_sources": MigrationComplexity.HIGH,
}

UNSUPPORTED_VISUAL_TYPES = {"network_diagram", "qlik_extension", "proprietary_map"}


def _score_complexity(asset_meta: dict) -> MigrationComplexity:
    visual_types = set(v.lower() for v in asset_meta.get("visualisation_types", []))
    if visual_types & UNSUPPORTED_VISUAL_TYPES:
        return MigrationComplexity.UNSUPPORTED

    calc_field_count = len(asset_meta.get("calculated_fields", []))
    data_sources = asset_meta.get("data_sources", [])

    if len(data_sources) > 1:
        return MigrationComplexity.HIGH

    if calc_field_count >= 15:
        return MigrationComplexity.HIGH
    elif calc_field_count >= 5:
        return MigrationComplexity.MEDIUM

    return MigrationComplexity.LOW


async def assessment_agent(state: MigrationState) -> MigrationState:
    platform = state["source_platform"]
    credentials = state["source_credentials"]
    migration_id = state["migration_id"]

    connector_cls = _CONNECTOR_MAP[platform]
    connector = connector_cls(credentials)

    await _emit_event(state, "assessment", "started", {"platform": platform})

    raw_assets = await connector.discover_assets()
    inventory: list[AssetInventoryItem] = []
    unsupported = []

    for raw in raw_assets:
        complexity = _score_complexity(raw)
        item: AssetInventoryItem = {
            "id": raw.get("id", str(uuid.uuid4())),
            "name": raw.get("name", "Unknown"),
            "type": raw.get("type", "report"),
            "owner": raw.get("owner", ""),
            "last_modified": raw.get("last_modified", datetime.utcnow().isoformat()),
            "data_sources": raw.get("data_sources", []),
            "calculated_fields": raw.get("calculated_fields", []),
            "visualisation_types": raw.get("visualisation_types", []),
            "complexity": complexity,
            "raw_metadata": raw,
        }
        inventory.append(item)
        if complexity == MigrationComplexity.UNSUPPORTED:
            unsupported.append(raw.get("name", item["id"]))

    by_complexity = {}
    by_type = {}
    for item in inventory:
        by_complexity[item["complexity"]] = by_complexity.get(item["complexity"], 0) + 1
        by_type[item["type"]] = by_type.get(item["type"], 0) + 1

    summary = {
        "total": len(inventory),
        "by_complexity": by_complexity,
        "by_type": by_type,
        "unsupported_count": len(unsupported),
        "assessed_at": datetime.utcnow().isoformat(),
    }

    await _emit_event(state, "assessment", "completed", summary)

    return {
        **state,
        "asset_inventory": inventory,
        "assessment_summary": summary,
        "unsupported_patterns": unsupported,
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
    state.setdefault("audit_entries", []).append({
        **entry,
        "actor": "system",
    })
