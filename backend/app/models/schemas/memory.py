"""Memory schemas."""
from datetime import datetime
from typing import Dict, Any, List
from uuid import UUID

from pydantic import BaseModel, Field


class MemoryEntryResponse(BaseModel):
    """Memory entry response schema (no embedding)."""
    
    id: UUID
    content: str
    metadata: Dict[str, Any]
    created_at: datetime
    
    model_config = {"from_attributes": True}


class MemorySearchRequest(BaseModel):
    """Memory search request schema."""
    
    query: str = Field(min_length=1, description="Search query")
    top_k: int = Field(default=5, ge=1, le=20, description="Number of results")


class MemorySearchResponse(BaseModel):
    """Memory search response schema."""
    
    results: List[MemoryEntryResponse]
    query: str


class MemoryListResponse(BaseModel):
    """Memory list response schema."""
    
    memories: List[MemoryEntryResponse]
    total: int
