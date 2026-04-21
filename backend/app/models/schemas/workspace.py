"""Workspace schemas."""
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class WorkspaceResponse(BaseModel):
    """Workspace response schema."""
    
    id: UUID
    name: str
    slug: str
    plan: str
    rate_limit_per_minute: int
    created_at: datetime
    
    model_config = {"from_attributes": True}
