"""Approval policy engine.

Rules:
  low risk    -> auto_approved
  medium risk -> requires senior or above
  high risk   -> requires manager or above
  critical    -> requires platform_admin
"""
from datetime import datetime, timedelta
from typing import Optional
import uuid

import structlog
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.models import (
    AgentSession, Approval, Employee,
    ApprovalStatus, SessionStatus, RiskLevel, EmployeeRole,
)

log = structlog.get_logger()

RISK_REQUIRED_ROLE: dict[RiskLevel, EmployeeRole] = {
    RiskLevel.low: EmployeeRole.employee,       # auto approved
    RiskLevel.medium: EmployeeRole.senior,
    RiskLevel.high: EmployeeRole.manager,
    RiskLevel.critical: EmployeeRole.platform_admin,
}

APPROVAL_TTL_HOURS = 48


async def create_approval_for_session(session: AgentSession, db: AsyncSession) -> Approval:
    required_role = RISK_REQUIRED_ROLE[session.risk_level]

    if session.risk_level == RiskLevel.low:
        approval = Approval(
            session_id=session.id,
            status=ApprovalStatus.auto_approved,
            required_role=required_role,
            decided_at=datetime.utcnow(),
        )
        session.status = SessionStatus.approved
    else:
        approval = Approval(
            session_id=session.id,
            status=ApprovalStatus.pending,
            required_role=required_role,
            expires_at=datetime.utcnow() + timedelta(hours=APPROVAL_TTL_HOURS),
        )
        session.status = SessionStatus.pending_approval

    db.add(approval)
    await db.commit()
    await db.refresh(approval)
    log.info("approval_created", session_id=str(session.id), status=approval.status, required_role=required_role)
    return approval


async def can_approve(approver: Employee, approval: Approval) -> bool:
    """Check if the approver has sufficient role for this approval."""
    role_order = [r for r in EmployeeRole]
    approver_idx = role_order.index(approver.role)
    required_idx = role_order.index(approval.required_role)
    return approver_idx >= required_idx


async def process_approval_decision(
    approval_id: uuid.UUID,
    approver: Employee,
    decision: ApprovalStatus,
    notes: Optional[str],
    db: AsyncSession,
) -> Approval:
    result = await db.execute(select(Approval).where(Approval.id == approval_id))
    approval = result.scalar_one_or_none()
    if not approval:
        raise ValueError(f"Approval {approval_id} not found")

    if approval.status != ApprovalStatus.pending:
        raise ValueError(f"Approval is already in state: {approval.status}")

    if approval.expires_at and datetime.utcnow() > approval.expires_at:
        approval.status = ApprovalStatus.expired
        await db.commit()
        raise ValueError("Approval request has expired")

    if not await can_approve(approver, approval):
        raise PermissionError(f"Approver role {approver.role} insufficient for required role {approval.required_role}")

    approval.approver_id = approver.id
    approval.status = decision
    approval.notes = notes
    approval.decided_at = datetime.utcnow()

    # Update session status
    session_result = await db.execute(select(AgentSession).where(AgentSession.id == approval.session_id))
    session = session_result.scalar_one()
    session.status = SessionStatus.approved if decision == ApprovalStatus.approved else SessionStatus.rejected

    await db.commit()
    await db.refresh(approval)
    log.info("approval_decided", approval_id=str(approval_id), decision=decision, approver=approver.email)
    return approval


async def get_pending_approvals_for_approver(approver: Employee, db: AsyncSession) -> list[Approval]:
    """Return approvals that this employee has the role to process."""
    role_order = list(EmployeeRole)
    approver_idx = role_order.index(approver.role)
    eligible_roles = role_order[:approver_idx + 1]

    result = await db.execute(
        select(Approval)
        .where(
            and_(
                Approval.status == ApprovalStatus.pending,
                Approval.required_role.in_(eligible_roles),
            )
        )
        .order_by(Approval.created_at)
    )
    return list(result.scalars())
