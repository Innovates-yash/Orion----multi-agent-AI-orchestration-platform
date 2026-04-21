"""Analytics schemas."""
from datetime import date, datetime
from typing import Dict, List
from uuid import UUID

from pydantic import BaseModel


class DailyCost(BaseModel):
    """Daily cost summary."""
    
    date: date
    cost_usd: float
    runs: int
    tokens: int


class CostAnalyticsResponse(BaseModel):
    """Cost analytics response."""
    
    period: str
    total_cost_usd: float
    total_runs: int
    total_tokens: int
    cost_by_day: List[DailyCost]
    cost_by_agent: Dict[str, float]
    cost_by_model: Dict[str, float]


class RunCostResponse(BaseModel):
    """Run cost breakdown response."""
    
    run_id: UUID
    goal: str
    total_cost_usd: float
    total_tokens: int
    breakdown: Dict[str, any]


class AuditLogResponse(BaseModel):
    """Audit log entry response."""
    
    id: UUID
    action: str
    resource_type: str
    resource_id: str | None
    details: Dict[str, any]
    created_at: datetime
    
    model_config = {"from_attributes": True}


class AuditLogListResponse(BaseModel):
    """Audit log list response."""
    
    logs: List[AuditLogResponse]
    total: int
