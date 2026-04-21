"""Agent run endpoint tests."""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db.user import User
from app.agents.state import TaskNode, PlannerOutput


@pytest.mark.asyncio
async def test_create_run_returns_pending_status(
    async_client: AsyncClient,
    test_user: User
):
    """Test creating a run returns pending status."""
    login_response = await async_client.post(
        "/api/v1/auth/login",
        json={
            "email": "test@example.com",
            "password": "testpassword123"
        }
    )
    token = login_response.json()["access_token"]
    
    with patch('app.services.run_service.asyncio.create_task'):
        response = await async_client.post(
            "/api/v1/runs",
            json={"goal": "Test goal for agent execution"},
            headers={"Authorization": f"Bearer {token}"}
        )
    
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "pending"
    assert data["goal"] == "Test goal for agent execution"
    assert "id" in data


@pytest.mark.asyncio
async def test_create_run_requires_goal_min_length(
    async_client: AsyncClient,
    test_user: User
):
    """Test creating a run requires minimum goal length."""
    login_response = await async_client.post(
        "/api/v1/auth/login",
        json={
            "email": "test@example.com",
            "password": "testpassword123"
        }
    )
    token = login_response.json()["access_token"]
    
    response = await async_client.post(
        "/api/v1/runs",
        json={"goal": "Short"},
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_planner_agent_returns_valid_task_dag():
    """Test planner agent returns valid task DAG structure."""
    from app.agents.planner import PlannerAgent
    
    planner = PlannerAgent()
    
    mock_response = MagicMock()
    mock_response.content = '''
    {
        "reasoning": "Breaking down the goal into research and analysis tasks",
        "tasks": [
            {
                "id": "task_1",
                "title": "Research topic",
                "description": "Search for information about the topic",
                "agent_type": "research",
                "depends_on": []
            },
            {
                "id": "task_2",
                "title": "Analyze data",
                "description": "Analyze the researched data",
                "agent_type": "data",
                "depends_on": ["task_1"]
            }
        ]
    }
    '''
    
    with patch.object(planner, '_get_llm') as mock_llm:
        mock_llm_instance = AsyncMock()
        mock_llm_instance.ainvoke = AsyncMock(return_value=mock_response)
        mock_llm.return_value = mock_llm_instance
        
        result = await planner.plan("Test goal", "workspace-123")
    
    assert "tasks" in result
    assert len(result["tasks"]) == 2
    assert result["tasks"][0]["id"] == "task_1"
    assert result["tasks"][0]["agent_type"] == "research"
    assert result["tasks"][1]["depends_on"] == ["task_1"]


@pytest.mark.asyncio
async def test_get_run_returns_tasks(
    async_client: AsyncClient,
    test_user: User
):
    """Test getting a run returns its tasks."""
    login_response = await async_client.post(
        "/api/v1/auth/login",
        json={
            "email": "test@example.com",
            "password": "testpassword123"
        }
    )
    token = login_response.json()["access_token"]
    
    with patch('app.services.run_service.asyncio.create_task'):
        create_response = await async_client.post(
            "/api/v1/runs",
            json={"goal": "Test goal with tasks"},
            headers={"Authorization": f"Bearer {token}"}
        )
    
    run_id = create_response.json()["id"]
    
    response = await async_client.get(
        f"/api/v1/runs/{run_id}",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == run_id
    assert "tasks" in data


@pytest.mark.asyncio
async def test_list_runs_pagination(
    async_client: AsyncClient,
    test_user: User
):
    """Test listing runs with pagination."""
    login_response = await async_client.post(
        "/api/v1/auth/login",
        json={
            "email": "test@example.com",
            "password": "testpassword123"
        }
    )
    token = login_response.json()["access_token"]
    
    response = await async_client.get(
        "/api/v1/runs?page=1&limit=10",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "runs" in data
    assert "total" in data
    assert isinstance(data["runs"], list)


@pytest.mark.asyncio
async def test_unauthorized_cannot_access_other_workspace_runs(
    async_client: AsyncClient,
    test_db: AsyncSession,
    test_user: User
):
    """Test users cannot access runs from other workspaces."""
    from app.models.db.workspace import Workspace
    from app.models.db.user import User as UserModel
    from app.core.security import get_password_hash
    
    other_workspace = Workspace(
        name="Other Workspace",
        slug="other-workspace",
        owner_id=None,
        plan="free"
    )
    test_db.add(other_workspace)
    await test_db.flush()
    other_workspace.owner_id = other_workspace.id
    
    other_user = UserModel(
        email="other@example.com",
        username="otheruser",
        hashed_password=get_password_hash("password123"),
        workspace_id=other_workspace.id,
        is_active=True
    )
    test_db.add(other_user)
    await test_db.commit()
    
    login_response = await async_client.post(
        "/api/v1/auth/login",
        json={
            "email": "test@example.com",
            "password": "testpassword123"
        }
    )
    token = login_response.json()["access_token"]
    
    with patch('app.services.run_service.asyncio.create_task'):
        other_login = await async_client.post(
            "/api/v1/auth/login",
            json={
                "email": "other@example.com",
                "password": "password123"
            }
        )
        other_token = other_login.json()["access_token"]
        
        create_response = await async_client.post(
            "/api/v1/runs",
            json={"goal": "Other workspace goal"},
            headers={"Authorization": f"Bearer {other_token}"}
        )
    
    other_run_id = create_response.json()["id"]
    
    response = await async_client.get(
        f"/api/v1/runs/{other_run_id}",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == 404
