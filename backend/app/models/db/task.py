"""Task database model."""
from sqlalchemy import Column, String, Text, Integer, DateTime, ForeignKey, UUID, JSON
from sqlalchemy.orm import relationship

from app.models.db.base import BaseModel


class Task(BaseModel):
    """Task model for individual agent tasks within a run."""
    
    __tablename__ = "tasks"
    
    run_id = Column(UUID(as_uuid=True), ForeignKey("agent_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    agent_type = Column(String, nullable=False, index=True)
    status = Column(String, nullable=False, default="pending", index=True)
    depends_on = Column(JSON, nullable=False, default=list)
    output = Column(Text, nullable=True)
    tokens_used = Column(Integer, default=0, nullable=False)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    run = relationship("AgentRun", back_populates="tasks")
