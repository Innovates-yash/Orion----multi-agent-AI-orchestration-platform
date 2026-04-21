"""Agent run database model."""
from sqlalchemy import Column, String, Integer, Float, Text, DateTime, ForeignKey, UUID
from sqlalchemy.orm import relationship

from app.models.db.base import BaseModel


class AgentRun(BaseModel):
    """Agent run model for tracking workflow executions."""
    
    __tablename__ = "agent_runs"
    
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    goal = Column(Text, nullable=False)
    status = Column(String, nullable=False, default="pending", index=True)
    total_tokens_used = Column(Integer, default=0, nullable=False)
    total_cost_usd = Column(Float, default=0.0, nullable=False)
    error_message = Column(Text, nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    tasks = relationship("Task", back_populates="run", cascade="all, delete-orphan")
