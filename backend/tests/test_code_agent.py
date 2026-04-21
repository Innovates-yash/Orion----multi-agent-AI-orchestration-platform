"""Code agent tests."""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from app.agents.code_agent import CodeAgent
from app.agents.state import TaskNode, AgentState
from app.tools.code_runner import CodeResult


@pytest.mark.asyncio
async def test_code_agent_executes_simple_python():
    """Test code agent executes simple Python code."""
    agent = CodeAgent()
    
    task: TaskNode = {
        "id": "task_1",
        "title": "Calculate sum",
        "description": "Write code to calculate sum of 1 to 10",
        "agent_type": "code",
        "depends_on": [],
        "status": "pending",
        "output": None
    }
    
    state: AgentState = {
        "goal": "Calculate sum",
        "tasks": [task],
        "current_task_id": "task_1",
        "agent_outputs": {},
        "error": None,
        "status": "running",
        "workspace_id": "workspace-123",
        "run_id": "run-123"
    }
    
    mock_code_response = MagicMock()
    mock_code_response.content = """```python
result = sum(range(1, 11))
print(f"Sum: {result}")
```"""
    
    mock_result = CodeResult(
        stdout="Sum: 55",
        stderr="",
        exit_code=0,
        success=True
    )
    
    with patch.object(agent, '_get_llm') as mock_llm:
        mock_llm_instance = AsyncMock()
        mock_llm_instance.ainvoke = AsyncMock(return_value=mock_code_response)
        mock_llm.return_value = mock_llm_instance
        
        with patch.object(agent.code_runner, 'execute', new=AsyncMock(return_value=mock_result)):
            result = await agent.run(task, state)
    
    assert "Code Execution Result" in result
    assert "Sum: 55" in result
    assert "Success: True" in result


@pytest.mark.asyncio
async def test_code_agent_retries_on_error():
    """Test code agent retries on error."""
    agent = CodeAgent()
    
    task: TaskNode = {
        "id": "task_1",
        "title": "Write code",
        "description": "Write Python code",
        "agent_type": "code",
        "depends_on": [],
        "status": "pending",
        "output": None
    }
    
    state: AgentState = {
        "goal": "Write code",
        "tasks": [task],
        "current_task_id": "task_1",
        "agent_outputs": {},
        "error": None,
        "status": "running",
        "workspace_id": "workspace-123",
        "run_id": "run-123"
    }
    
    mock_initial_code = MagicMock()
    mock_initial_code.content = """```python
print(undefined_variable)
```"""
    
    mock_fixed_code = MagicMock()
    mock_fixed_code.content = """```python
result = "Fixed"
print(result)
```"""
    
    error_result = CodeResult(
        stdout="",
        stderr="NameError: name 'undefined_variable' is not defined",
        exit_code=1,
        success=False
    )
    
    success_result = CodeResult(
        stdout="Fixed",
        stderr="",
        exit_code=0,
        success=True
    )
    
    with patch.object(agent, '_get_llm') as mock_llm:
        mock_llm_instance = AsyncMock()
        mock_llm_instance.ainvoke = AsyncMock(side_effect=[mock_initial_code, mock_fixed_code])
        mock_llm.return_value = mock_llm_instance
        
        with patch.object(agent.code_runner, 'execute', new=AsyncMock(side_effect=[error_result, success_result])):
            result = await agent.run(task, state)
    
    assert "Fixed" in result
    assert "Success: True" in result
