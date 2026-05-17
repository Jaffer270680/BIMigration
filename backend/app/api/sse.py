"""Server-Sent Events (SSE) endpoint for real-time migration progress."""
import asyncio
import json
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from sqlalchemy import select

from app.models.database import AsyncSessionLocal, Migration

router = APIRouter(tags=["sse"])


@router.get("/migrations/{migration_id}/stream")
async def stream_migration(migration_id: str):
    async def event_generator():
        last_event_count = 0
        retries = 0
        max_retries = 900  # 15 minutes at 1s interval

        while retries < max_retries:
            try:
                async with AsyncSessionLocal() as db:
                    result = await db.execute(
                        select(Migration).where(Migration.id == migration_id)
                    )
                    migration = result.scalar_one_or_none()

                if not migration:
                    yield f"event: error\ndata: {json.dumps({'message': 'Migration not found'})}\n\n"
                    return

                state = migration.state_json or {}
                events = state.get("events", [])

                for event in events[last_event_count:]:
                    payload = json.dumps(event)
                    yield f"event: agent_update\ndata: {payload}\n\n"
                last_event_count = len(events)

                if migration.status in ("completed", "failed", "cancelled"):
                    yield f"event: migration_done\ndata: {json.dumps({'status': migration.status})}\n\n"
                    return

                yield f": heartbeat\n\n"
                await asyncio.sleep(1)
                retries += 1

            except asyncio.CancelledError:
                return
            except Exception as exc:
                yield f"event: error\ndata: {json.dumps({'message': str(exc)})}\n\n"
                await asyncio.sleep(2)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )
