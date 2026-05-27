"""API routers — sharing."""
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.auth import get_current_employee
from app.models import (
    Share, AgentSession, Employee, EmployeeRole, ShareStatus, get_db,
)
from app.share_policy import create_share, get_sessions_shared_with, revoke_share

router = APIRouter(prefix="/shares", tags=["shares"])


class ShareCreate(BaseModel):
    session_id: uuid.UUID
    target_employee_id: Optional[uuid.UUID] = None
    target_role: Optional[EmployeeRole] = None
    target_department: Optional[str] = None
    can_view_output: bool = True
    can_view_prompt: bool = False
    can_download_artifact: bool = False
    expires_at: Optional[datetime] = None


class ShareOut(BaseModel):
    id: uuid.UUID
    session_id: uuid.UUID
    owner_id: uuid.UUID
    target_employee_id: Optional[uuid.UUID]
    target_role: Optional[EmployeeRole]
    target_department: Optional[str]
    can_view_output: bool
    can_view_prompt: bool
    can_download_artifact: bool
    status: ShareStatus
    expires_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


@router.post("", response_model=ShareOut, status_code=201)
async def share_session(
    body: ShareCreate,
    employee: Employee = Depends(get_current_employee),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(AgentSession).where(AgentSession.id == body.session_id))
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    try:
        share = await create_share(
            session=session,
            owner=employee,
            target_employee_id=body.target_employee_id,
            target_role=body.target_role,
            target_department=body.target_department,
            can_view_output=body.can_view_output,
            can_view_prompt=body.can_view_prompt,
            can_download_artifact=body.can_download_artifact,
            expires_at=body.expires_at,
            db=db,
        )
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return share


@router.get("/shared-with-me")
async def list_shared_with_me(
    employee: Employee = Depends(get_current_employee),
    db: AsyncSession = Depends(get_db),
):
    sessions = await get_sessions_shared_with(employee, db)
    return [{"id": str(s.id), "title": s.title, "status": s.status, "owner_id": str(s.owner_id)} for s in sessions]


@router.delete("/{share_id}", status_code=204)
async def revoke(
    share_id: uuid.UUID,
    employee: Employee = Depends(get_current_employee),
    db: AsyncSession = Depends(get_db),
):
    try:
        await revoke_share(share_id, employee, db)
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
