"""Research agent tests."""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from app.agents.research_agent import ResearchAgent
from app.agents.state import TaskNode, AgentState
from app.tools.web_search import SearchResult


@pytest.mark.asyncio
async def test_research_agent_returns_markdown_with_citations():
    """Test research agent returns markdown with citations."""
    agent = ResearchAgent()
    
    task: TaskNode = {
        "id": "task_1",
        "title": "Research AI trends",
        "description": "Research the latest trends in AI technology",
        "agent_type": "research",
        "depends_on": [],
        "status": "pending",
        "output": None
    }
    
    state: AgentState = {
        "goal": "Learn about AI",
        "tasks": [task],
        "current_task_id": "task_1",
        "agent_outputs": {},
        "error": None,
        "status": "running",
        "workspace_id": "workspace-123",
        "run_id": "run-123"
    }
    
    mock_search_results = [
        SearchResult(
            title="AI Trends 2024",
            url="https://example.com/ai-trends",
            content="Latest AI trends include...",
            score=0.95
        )
    ]
    
    mock_llm_response = MagicMock()
    mock_llm_response.content = "AI trends query"
    
    mock_synthesis_response = MagicMock()
    mock_synthesis_response.content = """# AI Trends Research

## Key Findings
- Trend 1: Advanced language models
- Trend 2: Multimodal AI

[Source: https://example.com/ai-trends]"""
    
    with patch.object(agent.search_tool, 'search', new=AsyncMock(return_value=mock_search_results)):
        with patch.object(agent.browser_tool, 'scrape', new=AsyncMock(return_value="Scraped content")):
            with patch.object(agent, '_get_llm') as mock_llm:
                mock_llm_instance = AsyncMock()
                mock_llm_instance.ainvoke = AsyncMock(side_effect=[mock_llm_response, mock_synthesis_response])
                mock_llm.return_value = mock_llm_instance
                
                result = await agent.run(task, state)
    
    assert "AI Trends" in result
    assert "Source:" in result or "https://" in result
    assert isinstance(result, str)


@pytest.mark.asyncio
async def test_research_agent_handles_search_failure_gracefully():
    """Test research agent handles search failures gracefully."""
    agent = ResearchAgent()
    
    task: TaskNode = {
        "id": "task_1",
        "title": "Research topic",
        "description": "Research a topic",
        "agent_type": "research",
        "depends_on": [],
        "status": "pending",
        "output": None
    }
    
    state: AgentState = {
        "goal": "Research",
        "tasks": [task],
        "current_task_id": "task_1",
        "agent_outputs": {},
        "error": None,
        "status": "running",
        "workspace_id": "workspace-123",
        "run_id": "run-123"
    }
    
    mock_llm_response = MagicMock()
    mock_llm_response.content = "search query"
    
    mock_synthesis_response = MagicMock()
    mock_synthesis_response.content = "Research summary with limited data"
    
    with patch.object(agent.search_tool, 'search', new=AsyncMock(return_value=[])):
        with patch.object(agent.browser_tool, 'scrape', new=AsyncMock(return_value="")):
            with patch.object(agent, '_get_llm') as mock_llm:
                mock_llm_instance = AsyncMock()
                mock_llm_instance.ainvoke = AsyncMock(side_effect=[mock_llm_response, mock_synthesis_response])
                mock_llm.return_value = mock_llm_instance
                
                result = await agent.run(task, state)
    
    assert isinstance(result, str)
    assert len(result) > 0
