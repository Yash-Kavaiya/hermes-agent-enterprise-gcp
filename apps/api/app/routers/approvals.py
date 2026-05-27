"""API routers — approvals."""
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.auth import get_current_employee, require_role
from app.models import Approval, ApprovalStatus, EmployeeRole, Employee, get_db
from app.approval_policy import process_approval_decision, get_pending_approvals_for_approver

router = APIRouter(prefix="/approvals", tags=["approvals"])


class ApprovalDecision(BaseModel):
    decision: ApprovalStatus  # approved | rejected
    notes: Optional[str] = None


class ApprovalOut(BaseModel):
    id: uuid.UUID
    session_id: uuid.UUID
    approver_id: Optional[uuid.UUID]
    status: ApprovalStatus
    required_role: EmployeeRole
    reason: Optional[str]
    notes: Optional[str]
    decided_at: Optional[datetime]
    expires_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


@router.get("/pending", response_model=list[ApprovalOut])
async def list_pending(
    employee: Employee = Depends(get_current_employee),
    db: AsyncSession = Depends(get_db),
):
    return await get_pending_approvals_for_approver(employee, db)


@router.post("/{approval_id}/decide", response_model=ApprovalOut)
async def decide(
    approval_id: uuid.UUID,
    body: ApprovalDecision,
    employee: Employee = Depends(get_current_employee),
    db: AsyncSession = Depends(get_db),
):
    if body.decision not in (ApprovalStatus.approved, ApprovalStatus.rejected):
        raise HTTPException(status_code=400, detail="Decision must be approved or rejected")
    try:
        approval = await process_approval_decision(approval_id, employee, body.decision, body.notes, db)
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return approval


@router.get("/{approval_id}", response_model=ApprovalOut)
async def get_approval(
    approval_id: uuid.UUID,
    employee: Employee = Depends(get_current_employee),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Approval).where(Approval.id == approval_id))
    approval = result.scalar_one_or_none()
    if not approval:
        raise HTTPException(status_code=404, detail="Approval not found")
    return approval
