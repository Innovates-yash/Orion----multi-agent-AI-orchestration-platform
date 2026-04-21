"""Event type definitions for agent system."""
from datetime import datetime
from typing import Dict, Any, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class BaseEvent(BaseModel):
    """Base event with common fields."""
    
    event_id: UUID = Field(default_factory=uuid4)
    event_type: str
    run_id: str
    workspace_id: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class RunCreatedEvent(BaseEvent):
    """Event when a new run is created."""
    
    event_type: str = "run_created"
    goal: str
    user_id: str


class TaskStartedEvent(BaseEvent):
    """Event when a task starts execution."""
    
    event_type: str = "task_started"
    task_id: str
    task_title: str
    agent_type: str


class AgentThoughtEvent(BaseEvent):
    """Event for agent reasoning and tool usage."""
    
    event_type: str = "agent_thought"
    task_id: str
    thought: str
    thought_type: str  # reasoning, tool_call, tool_result, output


class TaskCompletedEvent(BaseEvent):
    """Event when a task completes."""
    
    event_type: str = "task_completed"
    task_id: str
    output_preview: str


class TaskFailedEvent(BaseEvent):
    """Event when a task fails."""
    
    event_type: str = "task_failed"
    task_id: str
    error: str


class RunCompletedEvent(BaseEvent):
    """Event when a run completes."""
    
    event_type: str = "run_completed"
    total_tasks: int
    completed_tasks: int
    total_cost_usd: float


class ApprovalRequiredEvent(BaseEvent):
    """Event when human approval is required."""
    
    event_type: str = "approval_required"
    task_id: str
    action_description: str
    action_payload: Dict[str, Any]


class ApprovalResponseEvent(BaseEvent):
    """Event for approval response."""
    
    event_type: str = "approval_response"
    task_id: str
    approved: bool
    user_id: str
