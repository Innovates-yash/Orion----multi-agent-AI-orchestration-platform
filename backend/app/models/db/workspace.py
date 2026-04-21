"""Workspace database model."""
from sqlalchemy import Column, String, Integer, UUID
from sqlalchemy.orm import relationship

from app.models.db.base import BaseModel


class Workspace(BaseModel):
    """Workspace model for multi-tenancy."""
    
    __tablename__ = "workspaces"
    
    name = Column(String, nullable=False)
    slug = Column(String, unique=True, nullable=False, index=True)
    owner_id = Column(UUID(as_uuid=True), nullable=False)
    plan = Column(String, default="free", nullable=False)
    rate_limit_per_minute = Column(Integer, default=10, nullable=False)
    
    users = relationship("User", back_populates="workspace", cascade="all, delete-orphan")
