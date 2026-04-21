"""Memory system tests."""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from app.memory.short_term import ShortTermMemory, Message
from app.memory.long_term import LongTermMemory
from app.memory.summarizer import MemorySummarizer


@pytest.mark.asyncio
async def test_short_term_add_and_retrieve():
    """Test adding and retrieving messages from short-term memory."""
    mock_redis = AsyncMock()
    mock_redis.rpush = AsyncMock()
    mock_redis.expire = AsyncMock()
    mock_redis.lrange = AsyncMock(return_value=[
        '{"role": "user", "content": "Hello", "timestamp": "2024-01-01T00:00:00"}'
    ])
    
    memory = ShortTermMemory(mock_redis)
    
    await memory.add_message("run-123", "user", "Hello")
    
    messages = await memory.get_history("run-123")
    
    assert len(messages) == 1
    assert messages[0].role == "user"
    assert messages[0].content == "Hello"


@pytest.mark.asyncio
async def test_short_term_token_count():
    """Test token count estimation."""
    mock_redis = AsyncMock()
    mock_redis.lrange = AsyncMock(return_value=[
        '{"role": "user", "content": "' + ("word " * 100) + '", "timestamp": "2024-01-01T00:00:00"}'
    ])
    
    memory = ShortTermMemory(mock_redis)
    
    token_count = await memory.get_token_count("run-123")
    
    assert token_count > 0
    assert isinstance(token_count, int)


@pytest.mark.asyncio
async def test_summarizer_triggers_at_limit():
    """Test summarizer triggers when token limit exceeded."""
    mock_redis = AsyncMock()
    mock_redis.lrange = AsyncMock(return_value=[
        '{"role": "user", "content": "' + ("word " * 1000) + '", "timestamp": "2024-01-01T00:00:00"}',
        '{"role": "assistant", "content": "' + ("word " * 1000) + '", "timestamp": "2024-01-01T00:01:00"}'
    ])
    mock_redis.delete = AsyncMock()
    mock_redis.rpush = AsyncMock()
    mock_redis.expire = AsyncMock()
    
    short_term = ShortTermMemory(mock_redis)
    summarizer = MemorySummarizer()
    
    mock_llm_response = MagicMock()
    mock_llm_response.content = "Summary of conversation"
    
    with patch.object(summarizer.llm, 'ainvoke', new=AsyncMock(return_value=mock_llm_response)):
        await summarizer.maybe_summarize("run-123", short_term)
    
    mock_redis.delete.assert_called_once()
    mock_redis.rpush.assert_called_once()


@pytest.mark.asyncio
async def test_long_term_store_and_search(test_db):
    """Test storing and searching in long-term memory."""
    long_term = LongTermMemory()
    
    with patch.object(long_term, '_generate_embedding', new=AsyncMock(return_value=[0.1] * 1536)):
        memory_id = await long_term.store(
            test_db,
            "workspace-123",
            "Test memory content",
            {"type": "test"},
            "run-123"
        )
    
    assert memory_id is not None
    
    with patch.object(long_term, '_generate_embedding', new=AsyncMock(return_value=[0.1] * 1536)):
        results = await long_term.search(
            test_db,
            "workspace-123",
            "test query",
            top_k=5
        )
    
    assert isinstance(results, list)


@pytest.mark.asyncio
async def test_memory_search_api_endpoint(async_client, test_user):
    """Test memory search API endpoint."""
    login_response = await async_client.post(
        "/api/v1/auth/login",
        json={
            "email": "test@example.com",
            "password": "testpassword123"
        }
    )
    token = login_response.json()["access_token"]
    
    response = await async_client.post(
        "/api/v1/memory/search",
        json={"query": "test query", "top_k": 5},
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "results" in data
    assert "query" in data
    assert data["query"] == "test query"


@pytest.mark.asyncio
async def test_delete_memory_requires_same_workspace(async_client, test_user, test_db):
    """Test deleting memory requires same workspace."""
    from app.models.db.memory_entry import MemoryEntry
    from app.models.db.workspace import Workspace
    from uuid import uuid4
    
    other_workspace = Workspace(
        name="Other Workspace",
        slug="other-workspace-mem",
        owner_id=uuid4(),
        plan="free"
    )
    test_db.add(other_workspace)
    await test_db.flush()
    
    other_memory = MemoryEntry(
        workspace_id=other_workspace.id,
        content="Other workspace memory",
        embedding=[0.0] * 1536,
        metadata={}
    )
    test_db.add(other_memory)
    await test_db.commit()
    await test_db.refresh(other_memory)
    
    login_response = await async_client.post(
        "/api/v1/auth/login",
        json={
            "email": "test@example.com",
            "password": "testpassword123"
        }
    )
    token = login_response.json()["access_token"]
    
    response = await async_client.delete(
        f"/api/v1/memory/{other_memory.id}",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == 404
