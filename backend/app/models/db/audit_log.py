"""Audit log database model."""
from sqlalchemy import Column, String, Text, ForeignKey, UUID
from sqlalchemy.dialects.postgresql import JSONB

from app.models.db.base import BaseModel


class AuditLog(BaseModel):
    """Audit log model for tracking all system actions."""
    
    __tablename__ = "audit_logs"
    
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    action = Column(String, nullable=False, index=True)
    resource_type = Column(String, nullable=False)
    resource_id = Column(String, nullable=True)
    details = Column(JSONB, nullable=False, default=dict)
    ip_address = Column(String, nullable=True)
