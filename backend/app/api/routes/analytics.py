"""Analytics and cost tracking endpoints."""
from datetime import datetime, timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import PlainTextResponse
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.db.user import User
from app.models.db.agent_run import AgentRun
from app.models.db.audit_log import AuditLog
from app.models.schemas.analytics import (
    CostAnalyticsResponse,
    RunCostResponse,
    AuditLogListResponse,
    AuditLogResponse,
    DailyCost
)
from app.observability.cost_tracker import cost_tracker
from app.observability.audit_log import audit_logger

router = APIRouter()


@router.get("/analytics/costs", response_model=CostAnalyticsResponse)
async def get_cost_analytics(
    period: str = Query("7d", regex="^(7d|30d|90d)$"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> CostAnalyticsResponse:
    """
    Get cost analytics for workspace.
    
    Args:
        period: Time period (7d, 30d, 90d)
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        Cost analytics
    """
    days_map = {"7d": 7, "30d": 30, "90d": 90}
    days = days_map[period]
    
    start_date = datetime.utcnow() - timedelta(days=days)
    
    result = await db.execute(
        select(AgentRun)
        .where(
            AgentRun.workspace_id == current_user.workspace_id,
            AgentRun.created_at >= start_date
        )
    )
    runs = result.scalars().all()
    
    total_cost = sum(run.total_cost_usd for run in runs)
    total_tokens = sum(run.total_tokens_used for run in runs)
    
    # Group by day
    cost_by_day = {}
    for run in runs:
        day = run.created_at.date()
        if day not in cost_by_day:
            cost_by_day[day] = {"cost": 0.0, "runs": 0, "tokens": 0}
        cost_by_day[day]["cost"] += run.total_cost_usd
        cost_by_day[day]["runs"] += 1
        cost_by_day[day]["tokens"] += run.total_tokens_used
    
    daily_costs = [
        DailyCost(
            date=day,
            cost_usd=data["cost"],
            runs=data["runs"],
            tokens=data["tokens"]
        )
        for day, data in sorted(cost_by_day.items())
    ]
    
    return CostAnalyticsResponse(
        period=period,
        total_cost_usd=total_cost,
        total_runs=len(runs),
        total_tokens=total_tokens,
        cost_by_day=daily_costs,
        cost_by_agent={"total": total_cost},
        cost_by_model={"gpt-4o": total_cost}
    )


@router.get("/analytics/runs/{run_id}/cost", response_model=RunCostResponse)
async def get_run_cost(
    run_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> RunCostResponse:
    """
    Get cost breakdown for a specific run.
    
    Args:
        run_id: Run identifier
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        Run cost breakdown
        
    Raises:
        HTTPException: If run not found
    """
    result = await db.execute(
        select(AgentRun).where(
            AgentRun.id == run_id,
            AgentRun.workspace_id == current_user.workspace_id
        )
    )
    run = result.scalar_one_or_none()
    
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Run not found"
        )
    
    breakdown = await cost_tracker.get_run_cost_breakdown(db, str(run_id))
    
    return RunCostResponse(
        run_id=run.id,
        goal=run.goal,
        total_cost_usd=run.total_cost_usd,
        total_tokens=run.total_tokens_used,
        breakdown={
            "cost_by_model": breakdown.cost_by_model,
            "cost_by_agent": breakdown.cost_by_agent
        }
    )


@router.get("/analytics/audit-log", response_model=AuditLogListResponse)
async def get_audit_log(
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> AuditLogListResponse:
    """
    Get paginated audit log.
    
    Args:
        page: Page number
        limit: Items per page
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        Paginated audit log
    """
    offset = (page - 1) * limit
    
    result = await db.execute(
        select(AuditLog)
        .where(AuditLog.workspace_id == current_user.workspace_id)
        .order_by(AuditLog.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    logs = result.scalars().all()
    
    count_result = await db.execute(
        select(func.count(AuditLog.id))
        .where(AuditLog.workspace_id == current_user.workspace_id)
    )
    total = count_result.scalar_one()
    
    return AuditLogListResponse(
        logs=[AuditLogResponse.model_validate(log) for log in logs],
        total=total
    )


@router.get("/analytics/audit-log/export", response_class=PlainTextResponse)
async def export_audit_log(
    start: datetime = Query(..., description="Start date"),
    end: datetime = Query(..., description="End date"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> str:
    """
    Export audit log as CSV.
    
    Args:
        start: Start date
        end: End date
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        CSV content
    """
    csv_content = await audit_logger.export_csv(
        db,
        str(current_user.workspace_id),
        start,
        end
    )
    
    return csv_content
