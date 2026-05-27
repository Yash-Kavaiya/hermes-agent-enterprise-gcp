"""Identity resolution from IAP headers or debug header."""
from typing import Optional
import structlog
from fastapi import Request, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.config import settings
from app.models import Employee, EmployeeRole, get_db

log = structlog.get_logger()

ELEVATED_ROLES = {EmployeeRole.senior, EmployeeRole.manager, EmployeeRole.admin, EmployeeRole.platform_admin}


def _extract_email(request: Request) -> Optional[str]:
    """Extract employee email from IAP header or debug header."""
    # Production: Google IAP sets this header after authentication
    iap_val = request.headers.get(settings.iap_header)
    if iap_val:
        # IAP format: "accounts.google.com:user@domain.com"
        if ":" in iap_val:
            return iap_val.split(":", 1)[1].strip().lower()
        return iap_val.strip().lower()

    # Local/dev: accept debug header only when explicitly enabled
    if settings.auto_provision_employees:
        debug_val = request.headers.get(settings.debug_email_header)
        if debug_val:
            return debug_val.strip().lower()

    return None


async def get_current_employee(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> Employee:
    email = _extract_email(request)
    if not email:
        raise HTTPException(status_code=401, detail="Not authenticated. Provide IAP or debug email header.")

    result = await db.execute(select(Employee).where(Employee.email == email, Employee.is_active == True))
    employee = result.scalar_one_or_none()

    if employee is None:
        if settings.auto_provision_employees:
            # Auto-provision for local dev
            employee = Employee(
                email=email,
                display_name=email.split("@")[0].replace(".", " ").title(),
                role=EmployeeRole.employee,
            )
            db.add(employee)
            await db.commit()
            await db.refresh(employee)
            log.info("auto_provisioned_employee", email=email)
        else:
            raise HTTPException(status_code=403, detail="Employee not found in directory.")

    return employee


def require_role(*roles: EmployeeRole):
    """Dependency factory that enforces minimum role."""
    async def checker(employee: Employee = Depends(get_current_employee)) -> Employee:
        if employee.role not in roles:
            raise HTTPException(
                status_code=403,
                detail=f"Requires one of roles: {[r.value for r in roles]}. Your role: {employee.role.value}",
            )
        return employee
    return checker


def is_elevated(employee: Employee) -> bool:
    return employee.role in ELEVATED_ROLES
