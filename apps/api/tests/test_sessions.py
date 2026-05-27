"""Tests for session creation and approval routing."""
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Employee, SessionStatus


@pytest.mark.asyncio
async def test_create_low_risk_session_auto_approved(client: AsyncClient, employee_user: Employee):
    resp = await client.post(
        "/api/v1/sessions",
        json={"title": "Test low risk", "prompt": "say hello", "risk_level": "low"},
        headers={"X-Debug-Email": employee_user.email},
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["status"] == "approved"
    assert data["risk_level"] == "low"


@pytest.mark.asyncio
async def test_create_medium_risk_session_pending(client: AsyncClient, employee_user: Employee):
    resp = await client.post(
        "/api/v1/sessions",
        json={"title": "Medium risk task", "prompt": "run analysis", "risk_level": "medium"},
        headers={"X-Debug-Email": employee_user.email},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["status"] == "pending_approval"


@pytest.mark.asyncio
async def test_create_high_risk_session_pending(client: AsyncClient, employee_user: Employee):
    resp = await client.post(
        "/api/v1/sessions",
        json={"title": "High risk task", "prompt": "access systems", "risk_level": "high"},
        headers={"X-Debug-Email": employee_user.email},
    )
    assert resp.status_code == 201
    assert resp.json()["status"] == "pending_approval"


@pytest.mark.asyncio
async def test_list_sessions_only_own(client: AsyncClient, employee_user: Employee, senior_user: Employee):
    # Create session as employee
    await client.post(
        "/api/v1/sessions",
        json={"title": "My session", "prompt": "do work"},
        headers={"X-Debug-Email": employee_user.email},
    )
    # List as senior — should see only senior's sessions (none yet)
    resp = await client.get("/api/v1/sessions", headers={"X-Debug-Email": senior_user.email})
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.asyncio
async def test_get_session_forbidden_for_other_employee(
    client: AsyncClient, employee_user: Employee, senior_user: Employee
):
    create_resp = await client.post(
        "/api/v1/sessions",
        json={"title": "Private", "prompt": "secret"},
        headers={"X-Debug-Email": employee_user.email},
    )
    session_id = create_resp.json()["id"]
    resp = await client.get(f"/api/v1/sessions/{session_id}", headers={"X-Debug-Email": senior_user.email})
    assert resp.status_code == 403
