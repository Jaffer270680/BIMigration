"""Agent 08 – Migration Output & Publish Agent.

Packages verified Power BI artefacts into PBIX/PBIP and publishes
to the designated Power BI Service workspace.
"""
import subprocess
import tempfile
import os
from datetime import datetime
from app.agents.state import MigrationState, PublishResult
from app.powerbi.client import PowerBIClient


async def publish_agent(state: MigrationState) -> MigrationState:
    task = state.get("current_task")
    if not task:
        return state

    asset_id = task["asset_id"]
    workspace_id = state["target_workspace_id"]
    publish_mode = state.get("publish_mode", "CreateNew")

    model_artifact = state.get("model_artifacts", {}).get(asset_id, {})
    report_artifact = state.get("report_artifacts", {}).get(asset_id, {})

    pbi_client = PowerBIClient()

    with tempfile.TemporaryDirectory() as tmpdir:
        pbip_dir = os.path.join(tmpdir, task["asset_name"])
        os.makedirs(pbip_dir)

        # Write TMDL
        tmdl_path = os.path.join(pbip_dir, "dataset.tmdl")
        with open(tmdl_path, "w") as f:
            f.write(model_artifact.get("tmdl", ""))

        # Write Report JSON
        report_path = os.path.join(pbip_dir, "report.json")
        import json
        with open(report_path, "w") as f:
            json.dump(report_artifact.get("report_json", {}), f, indent=2)

        # Assemble PBIX using pbi-tools
        pbix_path = os.path.join(tmpdir, f"{task['asset_name']}.pbix")
        result = subprocess.run(
            ["pbi-tools", "compile", pbip_dir, "-outPath", pbix_path],
            capture_output=True,
            text=True,
            timeout=120,
        )
        if result.returncode != 0:
            await _emit_event(state, "publisher", "compile_failed", {
                "asset_id": asset_id,
                "error": result.stderr,
            })
            return state

        # Upload to Power BI Service
        upload_result = await pbi_client.upload_pbix(
            workspace_id=workspace_id,
            pbix_path=pbix_path,
            name=task["asset_name"],
            publish_mode=publish_mode,
        )

    # Configure dataset credentials & optional refresh
    if upload_result.get("dataset_id"):
        await pbi_client.configure_datasources(upload_result["dataset_id"])
        if state.get("auto_refresh", False):
            await pbi_client.trigger_refresh(upload_result["dataset_id"])

    publish_result: PublishResult = {
        "asset_id": asset_id,
        "workspace_id": workspace_id,
        "report_id": upload_result.get("report_id", ""),
        "dataset_id": upload_result.get("dataset_id", ""),
        "publish_url": upload_result.get("publish_url", ""),
        "refresh_status": upload_result.get("refresh_status", "not_triggered"),
        "published_at": datetime.utcnow().isoformat(),
    }

    existing_results = state.get("publish_results", [])
    existing_results.append(publish_result)

    await _emit_event(state, "publisher", "published", {
        "asset_id": asset_id,
        "publish_url": publish_result["publish_url"],
    })

    return {
        **state,
        "publish_results": existing_results,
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
