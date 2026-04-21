"""Task schemas."""
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel


class TaskCreateSchema(BaseModel):
    """Schema for creating a task."""
    
    run_id: UUID
    title: str
    description: str
    agent_type: str
    depends_on: List[str] = []
    status: str = "pending"


class TaskUpdateSchema(BaseModel):
    """Schema for updating a task."""
    
    status: Optional[str] = None
    output: Optional[str] = None
    tokens_used: Optional[int] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
