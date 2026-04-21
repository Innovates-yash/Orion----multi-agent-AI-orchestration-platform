"""Data agent tests."""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from app.agents.data_agent import DataAgent
from app.agents.state import TaskNode, AgentState
from app.tools.code_runner import CodeResult


@pytest.mark.asyncio
async def test_data_agent_generates_sql_query():
    """Test data agent generates SQL query."""
    agent = DataAgent()
    
    task: TaskNode = {
        "id": "task_1",
        "title": "Query users",
        "description": "Get all active users from database",
        "agent_type": "data",
        "depends_on": [],
        "status": "pending",
        "output": None
    }
    
    state: AgentState = {
        "goal": "Query data",
        "tasks": [task],
        "current_task_id": "task_1",
        "agent_outputs": {},
        "error": None,
        "status": "running",
        "workspace_id": "workspace-123",
        "run_id": "run-123"
    }
    
    mock_classify_response = MagicMock()
    mock_classify_response.content = "sql"
    
    mock_sql_response = MagicMock()
    mock_sql_response.content = "SELECT * FROM users WHERE is_active = true;"
    
    with patch.object(agent, '_get_llm') as mock_llm:
        mock_llm_instance = AsyncMock()
        mock_llm_instance.ainvoke = AsyncMock(side_effect=[mock_classify_response, mock_sql_response])
        mock_llm.return_value = mock_llm_instance
        
        result = await agent.run(task, state)
    
    assert "SQL Query Result" in result
    assert "SELECT" in result
    assert "users" in result


@pytest.mark.asyncio
async def test_data_agent_returns_chart_json_for_numeric_data():
    """Test data agent returns chart JSON for visualization tasks."""
    agent = DataAgent()
    
    task: TaskNode = {
        "id": "task_1",
        "title": "Visualize data",
        "description": "Create a chart showing sales by category",
        "agent_type": "data",
        "depends_on": [],
        "status": "pending",
        "output": None
    }
    
    state: AgentState = {
        "goal": "Visualize data",
        "tasks": [task],
        "current_task_id": "task_1",
        "agent_outputs": {},
        "error": None,
        "status": "running",
        "workspace_id": "workspace-123",
        "run_id": "run-123"
    }
    
    mock_classify_response = MagicMock()
    mock_classify_response.content = "pandas"
    
    mock_code_response = MagicMock()
    mock_code_response.content = """```python
import pandas as pd
data = {'Category': ['A', 'B', 'C'], 'Sales': [100, 200, 150]}
df = pd.DataFrame(data)
print(df)
```"""
    
    mock_exec_result = CodeResult(
        stdout="  Category  Sales\n0        A    100\n1        B    200\n2        C    150",
        stderr="",
        exit_code=0,
        success=True
    )
    
    with patch.object(agent, '_get_llm') as mock_llm:
        mock_llm_instance = AsyncMock()
        mock_llm_instance.ainvoke = AsyncMock(side_effect=[mock_classify_response, mock_code_response])
        mock_llm.return_value = mock_llm_instance
        
        with patch.object(agent.code_runner, 'execute', new=AsyncMock(return_value=mock_exec_result)):
            result = await agent.run(task, state)
    
    assert "Data Analysis Result" in result
    assert "pandas" in result or "Category" in result
    assert "Visualization" in result or "json" in result
