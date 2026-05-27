"""Tests for sharing policy."""
import pytest
from httpx import AsyncClient
from app.models import Employee


@pytest.mark.asyncio
async def test_owner_can_share_session_with_employee(
    client: AsyncClient, employee_user: Employee, senior_user: Employee
):
    create = await client.post(
        "/api/v1/sessions",
        json={"title": "Shareable", "prompt": "hello"},
        headers={"X-Debug-Email": employee_user.email},
    )
    session_id = create.json()["id"]

    share = await client.post(
        "/api/v1/shares",
        json={"session_id": session_id, "target_employee_id": str(senior_user.id)},
        headers={"X-Debug-Email": employee_user.email},
    )
    assert share.status_code == 201
    assert share.json()["status"] == "active"


@pytest.mark.asyncio
async def test_shared_with_me_returns_session(
    client: AsyncClient, employee_user: Employee, senior_user: Employee
):
    create = await client.post(
        "/api/v1/sessions",
        json={"title": "Shared session", "prompt": "test"},
        headers={"X-Debug-Email": employee_user.email},
    )
    session_id = create.json()["id"]

    await client.post(
        "/api/v1/shares",
        json={"session_id": session_id, "target_employee_id": str(senior_user.id)},
        headers={"X-Debug-Email": employee_user.email},
    )

    resp = await client.get("/api/v1/shares/shared-with-me", headers={"X-Debug-Email": senior_user.email})
    assert resp.status_code == 200
    ids = [s["id"] for s in resp.json()]
    assert session_id in ids


@pytest.mark.asyncio
async def test_non_owner_cannot_share_without_admin(
    client: AsyncClient, employee_user: Employee, senior_user: Employee
):
    create = await client.post(
        "/api/v1/sessions",
        json={"title": "Private session", "prompt": "secret"},
        headers={"X-Debug-Email": employee_user.email},
    )
    session_id = create.json()["id"]

    resp = await client.post(
        "/api/v1/shares",
        json={"session_id": session_id, "target_role": "employee"},
        headers={"X-Debug-Email": senior_user.email},  # senior is NOT the owner
    )
    assert resp.status_code == 403
