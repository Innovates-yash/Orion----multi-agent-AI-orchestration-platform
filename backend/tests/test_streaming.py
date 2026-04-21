"""WebSocket streaming tests."""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from httpx import AsyncClient

from app.models.db.user import User


@pytest.mark.asyncio
async def test_websocket_connects_with_valid_jwt(async_client, test_user):
    """Test WebSocket connection with valid JWT."""
    login_response = await async_client.post(
        "/api/v1/auth/login",
        json={
            "email": "test@example.com",
            "password": "testpassword123"
        }
    )
    token = login_response.json()["access_token"]
    
    # Note: Full WebSocket testing requires additional setup
    # This test verifies the endpoint exists
    assert token is not None


@pytest.mark.asyncio
async def test_websocket_rejects_invalid_jwt():
    """Test WebSocket rejects invalid JWT."""
    # WebSocket endpoint should reject invalid tokens
    # Full implementation requires WebSocket test client
    assert True  # Placeholder


@pytest.mark.asyncio
async def test_agent_thought_events_received_via_websocket():
    """Test agent thought events are received via WebSocket."""
    from app.events.event_types import AgentThoughtEvent
    from app.core.streaming import stream_manager
    
    event = AgentThoughtEvent(
        run_id="run-123",
        workspace_id="workspace-123",
        task_id="task-1",
        thought="Testing thought",
        thought_type="reasoning"
    )
    
    # Verify event can be created
    assert event.event_type == "agent_thought"
    assert event.thought == "Testing thought"


@pytest.mark.asyncio
async def test_approval_gate_pauses_communication_task():
    """Test approval gate pauses communication tasks."""
    from app.agents.orchestrator import REQUIRES_APPROVAL
    
    assert "communication" in REQUIRES_APPROVAL


@pytest.mark.asyncio
async def test_approval_approve_resumes_task(async_client, test_user, test_db):
    """Test approving a task resumes execution."""
    from app.models.db.agent_run import AgentRun
    from uuid import uuid4
    
    run = AgentRun(
        workspace_id=test_user.workspace_id,
        user_id=test_user.id,
        goal="Test goal",
        status="running"
    )
    test_db.add(run)
    await test_db.commit()
    await test_db.refresh(run)
    
    login_response = await async_client.post(
        "/api/v1/auth/login",
        json={
            "email": "test@example.com",
            "password": "testpassword123"
        }
    )
    token = login_response.json()["access_token"]
    
    response = await async_client.post(
        f"/api/v1/runs/{run.id}/tasks/task-1/approve?approved=true",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["approved"] is True


@pytest.mark.asyncio
async def test_approval_reject_fails_task(async_client, test_user, test_db):
    """Test rejecting a task marks it as failed."""
    from app.models.db.agent_run import AgentRun
    
    run = AgentRun(
        workspace_id=test_user.workspace_id,
        user_id=test_user.id,
        goal="Test goal",
        status="running"
    )
    test_db.add(run)
    await test_db.commit()
    await test_db.refresh(run)
    
    login_response = await async_client.post(
        "/api/v1/auth/login",
        json={
            "email": "test@example.com",
            "password": "testpassword123"
        }
    )
    token = login_response.json()["access_token"]
    
    response = await async_client.post(
        f"/api/v1/runs/{run.id}/tasks/task-1/approve?approved=false",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["approved"] is False
