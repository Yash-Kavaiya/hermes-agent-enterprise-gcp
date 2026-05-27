"""Share policy engine — controls who can share what with whom."""
from datetime import datetime
from typing import Optional
import uuid

import structlog
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_

from app.models import (
    AgentSession, Share, Employee,
    DataClassification, ShareStatus, EmployeeRole,
)

log = structlog.get_logger()

# Restricted classification requires manager+ to share
CLASSIFICATION_MIN_SHARE_ROLE = {
    DataClassification.public: EmployeeRole.employee,
    DataClassification.internal: EmployeeRole.employee,
    DataClassification.confidential: EmployeeRole.senior,
    DataClassification.restricted: EmployeeRole.manager,
}

ROLE_ORDER = list(EmployeeRole)


def _role_gte(role: EmployeeRole, minimum: EmployeeRole) -> bool:
    return ROLE_ORDER.index(role) >= ROLE_ORDER.index(minimum)


async def can_share(owner: Employee, session: AgentSession) -> tuple[bool, str]:
    min_role = CLASSIFICATION_MIN_SHARE_ROLE[session.classification]
    if not _role_gte(owner.role, min_role):
        return False, f"Classification {session.classification} requires role {min_role} to share"
    if session.owner_id != owner.id and not _role_gte(owner.role, EmployeeRole.admin):
        return False, "Only the session owner or an admin can share this session"
    return True, ""


async def create_share(
    session: AgentSession,
    owner: Employee,
    target_employee_id: Optional[uuid.UUID],
    target_role: Optional[EmployeeRole],
    target_department: Optional[str],
    can_view_output: bool,
    can_view_prompt: bool,
    can_download_artifact: bool,
    expires_at: Optional[datetime],
    db: AsyncSession,
) -> Share:
    ok, reason = await can_share(owner, session)
    if not ok:
        raise PermissionError(reason)

    if not any([target_employee_id, target_role, target_department]):
        raise ValueError("Must specify at least one share target: employee, role, or department")

    share = Share(
        session_id=session.id,
        owner_id=owner.id,
        target_employee_id=target_employee_id,
        target_role=target_role,
        target_department=target_department,
        can_view_output=can_view_output,
        can_view_prompt=can_view_prompt,
        can_download_artifact=can_download_artifact,
        expires_at=expires_at,
    )
    db.add(share)
    await db.commit()
    await db.refresh(share)
    log.info("share_created", session_id=str(session.id), owner=owner.email, share_id=str(share.id))
    return share


async def get_sessions_shared_with(employee: Employee, db: AsyncSession) -> list[AgentSession]:
    """Return sessions shared with this employee directly, by role, or by department."""
    now = datetime.utcnow()
    result = await db.execute(
        select(AgentSession)
        .join(Share, Share.session_id == AgentSession.id)
        .where(
            and_(
                Share.status == ShareStatus.active,
                or_(Share.expires_at == None, Share.expires_at > now),
                or_(
                    Share.target_employee_id == employee.id,
                    Share.target_role == employee.role,
                    Share.target_department == employee.department,
                ),
            )
        )
        .distinct()
    )
    return list(result.scalars())


async def revoke_share(share_id: uuid.UUID, requestor: Employee, db: AsyncSession) -> Share:
    result = await db.execute(select(Share).where(Share.id == share_id))
    share = result.scalar_one_or_none()
    if not share:
        raise ValueError("Share not found")
    if share.owner_id != requestor.id and not _role_gte(requestor.role, EmployeeRole.admin):
        raise PermissionError("Only the share owner or an admin can revoke a share")
    share.status = ShareStatus.revoked
    await db.commit()
    await db.refresh(share)
    return share
