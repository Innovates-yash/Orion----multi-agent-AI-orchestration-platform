"""Agent run schemas."""
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class TaskSchema(BaseModel):
    """Task schema for API responses."""
    
    id: UUID
    title: str
    description: str
    agent_type: str
    depends_on: List[str]
    status: str
    output: Optional[str] = None
    tokens_used: int = 0
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime
    
    model_config = {"from_attributes": True}


class RunCreateRequest(BaseModel):
    """Request schema for creating a new run."""
    
    goal: str = Field(min_length=10, description="User's goal description")


class RunResponse(BaseModel):
    """Response schema for agent run."""
    
    id: UUID
    goal: str
    status: str
    tasks: List[TaskSchema] = []
    total_cost_usd: float = 0.0
    total_tokens_used: int = 0
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime
    
    model_config = {"from_attributes": True}


class RunListResponse(BaseModel):
    """Response schema for list of runs."""
    
    runs: List[RunResponse]
    total: int
