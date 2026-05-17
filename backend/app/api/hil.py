"""Human-in-Loop review endpoints."""
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.database import get_db, HILReview

router = APIRouter(prefix="/migrations/{migration_id}/hil-reviews", tags=["hil"])


class HILDecision(BaseModel):
    decision: str  # approve | reject | edit_approve | skip
    rationale: str = ""
    edited_dax: str = ""
    reviewer_email: str = ""


@router.get("")
async def list_hil_reviews(migration_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(HILReview).where(HILReview.migration_id == migration_id)
        .order_by(HILReview.created_at.desc())
    )
    reviews = result.scalars().all()
    return [
        {
            "id": r.id,
            "asset_id": r.asset_id,
            "trigger_reason": r.trigger_reason,
            "llm_explanation": r.llm_explanation,
            "recommended_action": r.recommended_action,
            "status": r.status,
            "sla_deadline": r.sla_deadline,
            "source_expression": r.source_expression,
            "generated_dax": r.generated_dax,
            "created_at": r.created_at,
        }
        for r in reviews
    ]


@router.post("/{review_id}/decide")
async def decide_hil_review(
    migration_id: str,
    review_id: str,
    body: HILDecision,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(HILReview).where(HILReview.id == review_id))
    review = result.scalar_one_or_none()
    if not review:
        raise HTTPException(status_code=404, detail="HIL review not found")

    if body.decision not in ("approve", "reject", "edit_approve", "skip"):
        raise HTTPException(status_code=400, detail="Invalid decision value")

    review.reviewer_decision = body.decision
    review.reviewer_rationale = body.rationale
    review.reviewer_email = body.reviewer_email
    review.status = "resolved"
    review.resolved_at = datetime.utcnow()

    if body.decision == "edit_approve" and body.edited_dax:
        review.generated_dax = body.edited_dax

    await db.commit()
    return {"status": "resolved", "decision": body.decision}


@router.post("/batch-approve")
async def batch_approve(migration_id: str, review_ids: list[str], db: AsyncSession = Depends(get_db)):
    for review_id in review_ids:
        result = await db.execute(select(HILReview).where(HILReview.id == review_id))
        review = result.scalar_one_or_none()
        if review and review.status == "pending":
            review.reviewer_decision = "approve"
            review.status = "resolved"
            review.resolved_at = datetime.utcnow()
    await db.commit()
    return {"approved": len(review_ids)}
