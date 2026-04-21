"""LangGraph state definitions for agent orchestration."""
from typing import TypedDict, List, Optional, Dict


class TaskNode(TypedDict):
    """Task node in the execution graph."""
    
    id: str
    title: str
    description: str
    agent_type: str
    depends_on: List[str]
    status: str
    output: Optional[str]


class AgentState(TypedDict):
    """State for the agent orchestration workflow."""
    
    goal: str
    tasks: List[TaskNode]
    current_task_id: Optional[str]
    agent_outputs: Dict[str, str]
    error: Optional[str]
    status: str
    workspace_id: str
    run_id: str


class PlannerOutput(TypedDict):
    """Output from the planner agent."""
    
    tasks: List[TaskNode]
    reasoning: str
