"""Tests for admin authentication and audit logging."""

import pytest
from httpx import AsyncClient

from app.core.security import get_password_hash
from app.models.admin_user import AdminUser
from app.models.audit import AuditLog


@pytest.fixture
async def admin_user(db_session):
    """Create a test admin user."""
    user = AdminUser(
        username="test_admin",
        hashed_password=get_password_hash("secure_password"),
        role="ADMIN",
        is_active=True,
    )
    db_session.add(user)
    await db_session.flush()
    return user


@pytest.mark.asyncio
async def test_login_success(client: AsyncClient, admin_user: AdminUser):
    """Test successful login returns a JWT token."""
    response = await client.post(
        "/admin/login",
        data={"username": "test_admin", "password": "secure_password"},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_failure(client: AsyncClient, admin_user: AdminUser):
    """Test login fails with incorrect password."""
    response = await client.post(
        "/admin/login",
        data={"username": "test_admin", "password": "wrong_password"},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert response.status_code == 400
    assert "Incorrect username" in response.json()["detail"]


@pytest.fixture
def unauthenticated_client(client: AsyncClient):
    """Client without auth overrides."""
    from app.main import app

    # Save old overrides
    old_overrides = app.dependency_overrides.copy()

    # Remove auth overrides
    from app.api.deps import require_admin, require_authenticated

    app.dependency_overrides.pop(require_admin, None)
    app.dependency_overrides.pop(require_authenticated, None)

    yield client

    # Restore overrides
    app.dependency_overrides = old_overrides


@pytest.mark.asyncio
async def test_get_audit_logs_unauthenticated(unauthenticated_client: AsyncClient):
    """Test audit logs endpoint requires authentication."""
    response = await unauthenticated_client.get("/admin/audit-logs")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_audit_logs_authenticated(
    unauthenticated_client: AsyncClient, db_session, admin_user: AdminUser
):
    """Test audit logs endpoint returns logs when authenticated."""
    # Insert a fake audit log
    log = AuditLog(
        action="POST",
        resource="/admin/login",
        status="success",
        user_id=admin_user.id,
        username=admin_user.username,
    )
    db_session.add(log)
    await db_session.flush()

    # Authenticate
    login_res = await unauthenticated_client.post(
        "/admin/login",
        data={"username": "test_admin", "password": "secure_password"},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    token = login_res.json()["access_token"]

    # Get logs
    response = await unauthenticated_client.get(
        "/admin/audit-logs", headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    logs = response.json()
    assert len(logs) >= 1
    assert any(log_entry["action"] == "POST" for log_entry in logs)
