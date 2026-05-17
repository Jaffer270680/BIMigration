"""Migration lifecycle endpoints."""
import uuid
import asyncio
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.database import get_db, Migration
from app.agents.state import MigrationState, SourcePlatform
from app.agents.graph import build_graph

router = APIRouter(prefix="/migrations", tags=["migrations"])


class NewMigrationRequest(BaseModel):
    name: str
    source_platform: SourcePlatform
    source_credentials: dict
    target_workspace_id: str
    publish_mode: str = "CreateNew"
    auto_refresh: bool = False
    retry_threshold: int = 3
    hil_enabled: bool = True


class MigrationResponse(BaseModel):
    id: str
    name: str
    source_platform: str
    status: str
    created_at: datetime


@router.post("", response_model=MigrationResponse, status_code=201)
async def create_migration(
    body: NewMigrationRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    migration_id = str(uuid.uuid4())

    migration = Migration(
        id=migration_id,
        name=body.name,
        source_platform=body.source_platform,
        status="running",
    )
    db.add(migration)
    await db.commit()

    initial_state: MigrationState = {
        "migration_id": migration_id,
        "migration_name": body.name,
        "source_platform": body.source_platform,
        "target_workspace_id": body.target_workspace_id,
        "publish_mode": body.publish_mode,
        "auto_refresh": body.auto_refresh,
        "source_credentials": body.source_credentials,
        "asset_inventory": [],
        "assessment_summary": {},
        "unsupported_patterns": [],
        "migration_plan": [],
        "dependency_graph": {},
        "total_eta_minutes": 0,
        "classification_results": {},
        "current_task": None,
        "retry_count": 0,
        "metadata_ir": None,
        "model_artifacts": {},
        "report_artifacts": {},
        "verification_scores": {},
        "verification_history": [],
        "remediation_log": [],
        "hil_queue": [],
        "publish_results": [],
        "migration_summary": None,
        "audit_entries": [],
        "events": [],
    }

    background_tasks.add_task(_run_migration, migration_id, initial_state)

    return MigrationResponse(
        id=migration_id,
        name=body.name,
        source_platform=body.source_platform,
        status="running",
        created_at=datetime.utcnow(),
    )


@router.get("/{migration_id}")
async def get_migration(migration_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Migration).where(Migration.id == migration_id))
    migration = result.scalar_one_or_none()
    if not migration:
        raise HTTPException(status_code=404, detail="Migration not found")
    return {
        "id": migration.id,
        "name": migration.name,
        "source_platform": migration.source_platform,
        "status": migration.status,
        "state": migration.state_json,
        "created_at": migration.created_at,
        "updated_at": migration.updated_at,
    }


@router.get("")
async def list_migrations(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Migration).order_by(Migration.created_at.desc()))
    migrations = result.scalars().all()
    return [
        {
            "id": m.id,
            "name": m.name,
            "source_platform": m.source_platform,
            "status": m.status,
            "created_at": m.created_at,
        }
        for m in migrations
    ]


@router.post("/{migration_id}/cancel")
async def cancel_migration(migration_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Migration).where(Migration.id == migration_id))
    migration = result.scalar_one_or_none()
    if not migration:
        raise HTTPException(status_code=404, detail="Migration not found")
    migration.status = "cancelled"
    await db.commit()
    return {"status": "cancelled"}


async def _run_migration(migration_id: str, state: MigrationState):
    """Background task: execute the LangGraph migration pipeline."""
    from app.models.database import AsyncSessionLocal
    graph = build_graph()
    config = {"configurable": {"thread_id": migration_id}}

    try:
        final_state = None
        async for event in graph.astream(state, config=config):
            final_state = event

        async with AsyncSessionLocal() as db:
            result = await db.execute(select(Migration).where(Migration.id == migration_id))
            migration = result.scalar_one_or_none()
            if migration:
                migration.status = "completed"
                migration.state_json = final_state or {}
                migration.completed_at = datetime.utcnow()
                await db.commit()
    except Exception as exc:
        async with AsyncSessionLocal() as db:
            result = await db.execute(select(Migration).where(Migration.id == migration_id))
            migration = result.scalar_one_or_none()
            if migration:
                migration.status = "failed"
                migration.state_json = {"error": str(exc)}
                await db.commit()
