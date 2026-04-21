"""Authentication endpoint tests."""
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db.user import User


@pytest.mark.asyncio
async def test_register_success(async_client: AsyncClient, test_db: AsyncSession):
    """Test successful user registration."""
    response = await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": "newuser@example.com",
            "username": "newuser",
            "password": "password123",
            "workspace_name": "New Workspace"
        }
    )
    
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "newuser@example.com"
    assert data["username"] == "newuser"
    assert "id" in data
    assert "hashed_password" not in data


@pytest.mark.asyncio
async def test_register_duplicate_email_fails(
    async_client: AsyncClient,
    test_user: User
):
    """Test registration with duplicate email fails."""
    response = await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": test_user.email,
            "username": "differentuser",
            "password": "password123",
            "workspace_name": "Another Workspace"
        }
    )
    
    assert response.status_code == 400
    assert "already registered" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_login_success_returns_tokens(
    async_client: AsyncClient,
    test_user: User
):
    """Test successful login returns access and refresh tokens."""
    response = await async_client.post(
        "/api/v1/auth/login",
        json={
            "email": "test@example.com",
            "password": "testpassword123"
        }
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_wrong_password_fails(
    async_client: AsyncClient,
    test_user: User
):
    """Test login with wrong password fails."""
    response = await async_client.post(
        "/api/v1/auth/login",
        json={
            "email": "test@example.com",
            "password": "wrongpassword"
        }
    )
    
    assert response.status_code == 401
    assert "incorrect" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_get_me_requires_auth(async_client: AsyncClient):
    """Test /auth/me endpoint requires authentication."""
    response = await async_client.get("/api/v1/auth/me")
    
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_get_me_returns_user(
    async_client: AsyncClient,
    test_user: User
):
    """Test /auth/me returns authenticated user information."""
    login_response = await async_client.post(
        "/api/v1/auth/login",
        json={
            "email": "test@example.com",
            "password": "testpassword123"
        }
    )
    
    token = login_response.json()["access_token"]
    
    response = await async_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == test_user.email
    assert data["username"] == test_user.username
    assert "hashed_password" not in data
