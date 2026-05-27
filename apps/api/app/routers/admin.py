"""Admin endpoints for employee management."""
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.auth import require_role
from app.models import Employee, EmployeeRole, get_db

router = APIRouter(prefix="/admin", tags=["admin"])


class EmployeeCreate(BaseModel):
    email: str
    display_name: str
    role: EmployeeRole = EmployeeRole.employee
    department: Optional[str] = None
    manager_id: Optional[uuid.UUID] = None


class EmployeeUpdate(BaseModel):
    display_name: Optional[str] = None
    role: Optional[EmployeeRole] = None
    department: Optional[str] = None
    manager_id: Optional[uuid.UUID] = None
    is_active: Optional[bool] = None


class EmployeeOut(BaseModel):
    id: uuid.UUID
    email: str
    display_name: str
    role: EmployeeRole
    department: Optional[str]
    manager_id: Optional[uuid.UUID]
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


@router.get("/employees", response_model=list[EmployeeOut])
async def list_employees(
    _=Depends(require_role(EmployeeRole.admin, EmployeeRole.platform_admin)),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Employee).order_by(Employee.display_name))
    return list(result.scalars())


@router.post("/employees", response_model=EmployeeOut, status_code=201)
async def create_employee(
    body: EmployeeCreate,
    _=Depends(require_role(EmployeeRole.admin, EmployeeRole.platform_admin)),
    db: AsyncSession = Depends(get_db),
):
    existing = await db.execute(select(Employee).where(Employee.email == body.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Employee already exists")
    emp = Employee(**body.model_dump())
    db.add(emp)
    await db.commit()
    await db.refresh(emp)
    return emp


@router.patch("/employees/{employee_id}", response_model=EmployeeOut)
async def update_employee(
    employee_id: uuid.UUID,
    body: EmployeeUpdate,
    _=Depends(require_role(EmployeeRole.admin, EmployeeRole.platform_admin)),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Employee).where(Employee.id == employee_id))
    emp = result.scalar_one_or_none()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(emp, field, value)
    await db.commit()
    await db.refresh(emp)
    return emp
