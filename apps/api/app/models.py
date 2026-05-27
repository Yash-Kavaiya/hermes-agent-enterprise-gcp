"""Database models and async session factory."""
import uuid
from datetime import datetime
from enum import Enum as PyEnum
from typing import Optional

from sqlalchemy import (
    String, Text, DateTime, Enum, ForeignKey, Boolean, JSON, Integer,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from app.config import settings


class Base(DeclarativeBase):
    pass


# ─── Enums ──────────────────────────────────────────────────────────────────


class EmployeeRole(str, PyEnum):
    employee = "employee"
    senior = "senior"
    manager = "manager"
    admin = "admin"
    platform_admin = "platform_admin"


class ApprovalStatus(str, PyEnum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"
    auto_approved = "auto_approved"
    expired = "expired"


class SessionStatus(str, PyEnum):
    pending_approval = "pending_approval"
    approved = "approved"
    running = "running"
    completed = "completed"
    failed = "failed"
    rejected = "rejected"


class RiskLevel(str, PyEnum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class DataClassification(str, PyEnum):
    public = "public"
    internal = "internal"
    confidential = "confidential"
    restricted = "restricted"


class ShareStatus(str, PyEnum):
    active = "active"
    revoked = "revoked"
    expired = "expired"


# ─── Tables ─────────────────────────────────────────────────────────────────


class Employee(Base):
    __tablename__ = "employees"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(320), unique=True, nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(200), nullable=False)
    role: Mapped[EmployeeRole] = mapped_column(Enum(EmployeeRole), nullable=False, default=EmployeeRole.employee)
    department: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    manager_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    sessions: Mapped[list["AgentSession"]] = relationship("AgentSession", back_populates="owner", foreign_keys="AgentSession.owner_id")
    approvals_given: Mapped[list["Approval"]] = relationship("Approval", back_populates="approver", foreign_keys="Approval.approver_id")
    shares_given: Mapped[list["Share"]] = relationship("Share", back_populates="owner", foreign_keys="Share.owner_id")
    shares_received: Mapped[list["Share"]] = relationship("Share", back_populates="target_employee", foreign_keys="Share.target_employee_id")


class AgentSession(Base):
    __tablename__ = "agent_sessions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    capabilities: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    risk_level: Mapped[RiskLevel] = mapped_column(Enum(RiskLevel), nullable=False, default=RiskLevel.low)
    status: Mapped[SessionStatus] = mapped_column(Enum(SessionStatus), nullable=False, default=SessionStatus.pending_approval)
    classification: Mapped[DataClassification] = mapped_column(Enum(DataClassification), nullable=False, default=DataClassification.internal)
    output: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    gcs_artifact_path: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    metadata: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)

    owner: Mapped[Employee] = relationship("Employee", back_populates="sessions", foreign_keys=[owner_id])
    approval: Mapped[Optional["Approval"]] = relationship("Approval", back_populates="session", uselist=False)
    shares: Mapped[list["Share"]] = relationship("Share", back_populates="session")


class Approval(Base):
    __tablename__ = "approvals"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("agent_sessions.id"), nullable=False, unique=True)
    approver_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=True)
    status: Mapped[ApprovalStatus] = mapped_column(Enum(ApprovalStatus), nullable=False, default=ApprovalStatus.pending)
    required_role: Mapped[EmployeeRole] = mapped_column(Enum(EmployeeRole), nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    decided_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)

    session: Mapped[AgentSession] = relationship("AgentSession", back_populates="approval")
    approver: Mapped[Optional[Employee]] = relationship("Employee", back_populates="approvals_given", foreign_keys=[approver_id])


class Share(Base):
    __tablename__ = "shares"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("agent_sessions.id"), nullable=False)
    owner_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=False)
    target_employee_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=True)
    target_role: Mapped[Optional[EmployeeRole]] = mapped_column(Enum(EmployeeRole), nullable=True)
    target_department: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    can_view_output: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    can_view_prompt: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    can_download_artifact: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[ShareStatus] = mapped_column(Enum(ShareStatus), nullable=False, default=ShareStatus.active)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)

    session: Mapped[AgentSession] = relationship("AgentSession", back_populates="shares")
    owner: Mapped[Employee] = relationship("Employee", back_populates="shares_given", foreign_keys=[owner_id])
    target_employee: Mapped[Optional[Employee]] = relationship("Employee", back_populates="shares_received", foreign_keys=[target_employee_id])


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    actor_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    actor_email: Mapped[str] = mapped_column(String(320), nullable=False)
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(100), nullable=False)
    resource_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    details: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    ip_address: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)


# ─── Async DB Engine ─────────────────────────────────────────────────────────

engine = create_async_engine(settings.database_url, echo=settings.debug, pool_size=10, max_overflow=20)
async_session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def get_db():
    async with async_session_factory() as session:
        yield session


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
