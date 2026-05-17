"""Agent 03 – Planner Agent.

Generates an ordered migration plan with dependency resolution,
strategy assignment, and ETA estimation.
"""
import uuid
from datetime import datetime
from typing import List, Dict, Set

from app.agents.state import (
    MigrationState, AssetInventoryItem, MigrationTask,
    MigrationComplexity, MigrationStrategy, AssetStatus
)

_STRATEGY_MAP: Dict[MigrationComplexity, MigrationStrategy] = {
    MigrationComplexity.LOW: MigrationStrategy.DIRECT_MAP,
    MigrationComplexity.MEDIUM: MigrationStrategy.SEMI_AUTOMATED,
    MigrationComplexity.HIGH: MigrationStrategy.LLM_ASSISTED,
    MigrationComplexity.UNSUPPORTED: MigrationStrategy.MANUAL,
}

_ETA_MAP: Dict[MigrationComplexity, int] = {
    MigrationComplexity.LOW: 5,
    MigrationComplexity.MEDIUM: 12,
    MigrationComplexity.HIGH: 20,
    MigrationComplexity.UNSUPPORTED: 60,
}


def _build_dependency_graph(inventory: List[AssetInventoryItem]) -> Dict[str, List[str]]:
    """Build a simple DAG based on shared data sources (assets sharing a source depend on it)."""
    source_to_assets: Dict[str, List[str]] = {}
    for item in inventory:
        for ds in item["data_sources"]:
            source_to_assets.setdefault(ds, []).append(item["id"])

    dag: Dict[str, List[str]] = {item["id"]: [] for item in inventory}
    for ds, asset_ids in source_to_assets.items():
        if len(asset_ids) > 1:
            # Later assets in the list depend on the first (assumed to be the dataset)
            primary = asset_ids[0]
            for dependent in asset_ids[1:]:
                if primary != dependent:
                    dag[dependent].append(primary)
    return dag


def _topological_sort(dag: Dict[str, List[str]]) -> List[str]:
    visited: Set[str] = set()
    order: List[str] = []

    def dfs(node: str):
        if node in visited:
            return
        visited.add(node)
        for dep in dag.get(node, []):
            dfs(dep)
        order.append(node)

    for node in dag:
        dfs(node)
    return order


async def planner_agent(state: MigrationState) -> MigrationState:
    inventory = state["asset_inventory"]

    dag = _build_dependency_graph(inventory)
    sorted_ids = _topological_sort(dag)

    id_to_item = {item["id"]: item for item in inventory}
    tasks: List[MigrationTask] = []
    total_eta = 0

    for asset_id in sorted_ids:
        item = id_to_item.get(asset_id)
        if not item:
            continue

        complexity = item["complexity"]
        strategy = _STRATEGY_MAP[complexity]
        eta = _ETA_MAP[complexity]
        total_eta += eta

        tasks.append(MigrationTask(
            task_id=str(uuid.uuid4()),
            asset_id=asset_id,
            asset_name=item["name"],
            strategy=strategy,
            complexity=complexity,
            classification="",  # filled by Classification Agent
            estimated_duration_minutes=eta,
            dependencies=dag.get(asset_id, []),
            status=AssetStatus.PENDING,
        ))

    await _emit_event(state, "planner", "plan_generated", {
        "total_tasks": len(tasks),
        "total_eta_minutes": total_eta,
    })

    return {
        **state,
        "migration_plan": tasks,
        "dependency_graph": dag,
        "total_eta_minutes": total_eta,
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
