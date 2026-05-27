"""API routers — sessions."""
from typing import Optional
from datetime import datetime
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.auth import get_current_employee
from app.models import (
    AgentSession, Employee, SessionStatus, RiskLevel,
    DataClassification, get_db,
)
from app.approval_policy import create_approval_for_session

router = APIRouter(prefix="/sessions", tags=["sessions"])


class SessionCreate(BaseModel):
    title: str
    prompt: str
    capabilities: list[str] = []
    risk_level: RiskLevel = RiskLevel.low
    classification: DataClassification = DataClassification.internal
    metadata: dict = {}


class SessionOut(BaseModel):
    id: uuid.UUID
    title: str
    prompt: str
    capabilities: list[str]
    risk_level: RiskLevel
    status: SessionStatus
    classification: DataClassification
    output: Optional[str] = None
    error: Optional[str] = None
    gcs_artifact_path: Optional[str] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


@router.post("", response_model=SessionOut, status_code=201)
async def create_session(
    body: SessionCreate,
    employee: Employee = Depends(get_current_employee),
    db: AsyncSession = Depends(get_db),
):
    session = AgentSession(
        owner_id=employee.id,
        title=body.title,
        prompt=body.prompt,
        capabilities=body.capabilities,
        risk_level=body.risk_level,
        classification=body.classification,
        metadata=body.metadata,
    )
    db.add(session)
    await db.flush()
    await create_approval_for_session(session, db)
    await db.refresh(session)
    return session


@router.get("", response_model=list[SessionOut])
async def list_my_sessions(
    employee: Employee = Depends(get_current_employee),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(AgentSession)
        .where(AgentSession.owner_id == employee.id)
        .order_by(AgentSession.created_at.desc())
        .limit(100)
    )
    return list(result.scalars())


@router.get("/{session_id}", response_model=SessionOut)
async def get_session(
    session_id: uuid.UUID,
    employee: Employee = Depends(get_current_employee),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(AgentSession).where(AgentSession.id == session_id))
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    # Owner or admin can view; also via shares (checked in shares router)
    if session.owner_id != employee.id and employee.role.value not in ("admin", "platform_admin"):
        raise HTTPException(status_code=403, detail="Not authorized to view this session")
    return session
