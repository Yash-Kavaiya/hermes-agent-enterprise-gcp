"""Tests for approval workflow."""
import pytest
from httpx import AsyncClient
from app.models import Employee


@pytest.mark.asyncio
async def test_senior_can_approve_medium_risk(
    client: AsyncClient, employee_user: Employee, senior_user: Employee
):
    # Create medium-risk session
    create = await client.post(
        "/api/v1/sessions",
        json={"title": "Medium risk", "prompt": "do analysis", "risk_level": "medium"},
        headers={"X-Debug-Email": employee_user.email},
    )
    assert create.status_code == 201

    # Senior sees pending approval
    pending = await client.get("/api/v1/approvals/pending", headers={"X-Debug-Email": senior_user.email})
    assert pending.status_code == 200
    approvals = pending.json()
    assert len(approvals) >= 1
    approval_id = approvals[0]["id"]

    # Senior approves
    decide = await client.post(
        f"/api/v1/approvals/{approval_id}/decide",
        json={"decision": "approved", "notes": "Looks good"},
        headers={"X-Debug-Email": senior_user.email},
    )
    assert decide.status_code == 200
    assert decide.json()["status"] == "approved"


@pytest.mark.asyncio
async def test_employee_cannot_approve(
    client: AsyncClient, employee_user: Employee
):
    # Create medium-risk session
    create = await client.post(
        "/api/v1/sessions",
        json={"title": "Medium risk", "prompt": "x", "risk_level": "medium"},
        headers={"X-Debug-Email": employee_user.email},
    )
    # Get approval id
    pending = await client.get("/api/v1/approvals/pending", headers={"X-Debug-Email": employee_user.email})
    # Employee has no eligible approvals
    assert pending.json() == []


@pytest.mark.asyncio
async def test_high_risk_requires_manager(
    client: AsyncClient, employee_user: Employee, senior_user: Employee, manager_user: Employee
):
    create = await client.post(
        "/api/v1/sessions",
        json={"title": "High risk", "prompt": "critical ops", "risk_level": "high"},
        headers={"X-Debug-Email": employee_user.email},
    )
    assert create.status_code == 201

    # Senior should NOT see high-risk pending approval (requires manager)
    senior_pending = await client.get("/api/v1/approvals/pending", headers={"X-Debug-Email": senior_user.email})
    assert all(a["required_role"] in ("employee", "senior") for a in senior_pending.json())

    # Manager should see it
    mgr_pending = await client.get("/api/v1/approvals/pending", headers={"X-Debug-Email": manager_user.email})
    high_approvals = [a for a in mgr_pending.json() if a["required_role"] in ("manager", "high")]
    assert len(mgr_pending.json()) >= 1
