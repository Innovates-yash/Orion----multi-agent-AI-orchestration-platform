"""Memory entry database model."""
from sqlalchemy import Column, String, Text, ForeignKey, UUID
from sqlalchemy.dialects.postgresql import JSONB
from pgvector.sqlalchemy import Vector

from app.models.db.base import BaseModel


class MemoryEntry(BaseModel):
    """Memory entry model for long-term semantic memory."""
    
    __tablename__ = "memory_entries"
    
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False, index=True)
    run_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    content = Column(Text, nullable=False)
    embedding = Column(Vector(1536), nullable=False)
    metadata = Column(JSONB, nullable=False, default=dict)
