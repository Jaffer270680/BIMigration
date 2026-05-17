"""Migration summary export endpoints (PDF, Excel, JSON, CSV, PowerPoint)."""
import io
import json
import csv
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse, JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.database import get_db, Migration

router = APIRouter(prefix="/export", tags=["export"])


def _get_summary(state: dict) -> dict:
    return state.get("migration_summary", {})


@router.get("/{migration_id}/json")
async def export_json(migration_id: str, db: AsyncSession = Depends(get_db)):
    state = await _fetch_state(migration_id, db)
    return JSONResponse(content=state.get("migration_summary", {}))


@router.get("/{migration_id}/csv")
async def export_csv(migration_id: str, db: AsyncSession = Depends(get_db)):
    state = await _fetch_state(migration_id, db)
    summary = _get_summary(state)
    rows = summary.get("per_asset_table", [])

    output = io.StringIO()
    writer = csv.DictWriter(
        output,
        fieldnames=["source_name", "type", "strategy", "score", "status", "publish_url"],
    )
    writer.writeheader()
    writer.writerows(rows)

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=migration_{migration_id}.csv"},
    )


@router.get("/{migration_id}/excel")
async def export_excel(migration_id: str, db: AsyncSession = Depends(get_db)):
    try:
        import openpyxl
    except ImportError:
        raise HTTPException(status_code=500, detail="openpyxl not installed")

    state = await _fetch_state(migration_id, db)
    summary = _get_summary(state)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Migration Results"

    headers = ["Asset Name", "Type", "Strategy", "Score", "Status", "Publish URL"]
    ws.append(headers)

    for row in summary.get("per_asset_table", []):
        ws.append([
            row.get("source_name", ""),
            row.get("type", ""),
            row.get("strategy", ""),
            row.get("score", 0),
            row.get("status", ""),
            row.get("publish_url", ""),
        ])

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)

    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=migration_{migration_id}.xlsx"},
    )


async def _fetch_state(migration_id: str, db: AsyncSession) -> dict:
    result = await db.execute(select(Migration).where(Migration.id == migration_id))
    migration = result.scalar_one_or_none()
    if not migration:
        raise HTTPException(status_code=404, detail="Migration not found")
    return migration.state_json or {}
