"""Agent run endpoints."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.db.user import User
from app.models.schemas.agent_run import RunCreateRequest, RunResponse, RunListResponse
from app.services import run_service
from app.observability.audit_log import audit_logger

router = APIRouter()


@router.post("/runs", response_model=RunResponse, status_code=status.HTTP_201_CREATED)
async def create_run(
    request: RunCreateRequest,
    req: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> RunResponse:
    """
    Create a new agent run.
    
    Args:
        request: Run creation request
        req: FastAPI request object
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        Created run with pending status
    """
    run = await run_service.create_run(db, current_user, request.goal)
    await db.commit()
    await db.refresh(run)
    
    # Audit log
    await audit_logger.log(
        db=db,
        workspace_id=str(current_user.workspace_id),
        user_id=str(current_user.id),
        action="run.created",
        resource_type="agent_run",
        resource_id=str(run.id),
        details={"goal": request.goal},
        ip_address=req.client.host if req.client else None
    )
    await db.commit()
    
    return RunResponse(
        id=run.id,
        goal=run.goal,
        status=run.status,
        tasks=[],
        total_cost_usd=run.total_cost_usd,
        total_tokens_used=run.total_tokens_used,
        error_message=run.error_message,
        started_at=run.started_at,
        completed_at=run.completed_at,
        created_at=run.created_at
    )


@router.get("/runs", response_model=RunListResponse)
async def list_runs(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> RunListResponse:
    """
    List agent runs for current user's workspace.
    
    Args:
        page: Page number
        limit: Items per page
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        Paginated list of runs
    """
    runs, total = await run_service.list_runs(
        db,
        current_user.workspace_id,
        page,
        limit
    )
    
    return RunListResponse(
        runs=[
            RunResponse(
                id=run.id,
                goal=run.goal,
                status=run.status,
                tasks=[],
                total_cost_usd=run.total_cost_usd,
                total_tokens_used=run.total_tokens_used,
                error_message=run.error_message,
                started_at=run.started_at,
                completed_at=run.completed_at,
                created_at=run.created_at
            )
            for run in runs
        ],
        total=total
    )


@router.get("/runs/{run_id}", response_model=RunResponse)
async def get_run(
    run_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> RunResponse:
    """
    Get a specific agent run with all tasks.
    
    Args:
        run_id: Run identifier
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        Run details with tasks
        
    Raises:
        HTTPException: If run not found or unauthorized
    """
    run = await run_service.get_run(db, run_id, current_user.workspace_id)
    
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Run not found"
        )
    
    return RunResponse.model_validate(run)


@router.delete("/runs/{run_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_run(
    run_id: UUID,
    req: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> None:
    """
    Cancel or delete an agent run.
    
    Args:
        run_id: Run identifier
        req: FastAPI request object
        current_user: Current authenticated user
        db: Database session
        
    Raises:
        HTTPException: If run not found or unauthorized
    """
    deleted = await run_service.delete_run(db, run_id, current_user.workspace_id)
    
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Run not found"
        )
    
    # Audit log
    await audit_logger.log(
        db=db,
        workspace_id=str(current_user.workspace_id),
        user_id=str(current_user.id),
        action="run.deleted",
        resource_type="agent_run",
        resource_id=str(run_id),
        details={},
        ip_address=req.client.host if req.client else None
    )
    
    await db.commit()


@router.post("/runs/{run_id}/tasks/{task_id}/approve")
async def approve_task(
    run_id: UUID,
    task_id: str,
    approved: bool,
    req: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> dict:
    """
    Approve or reject a task requiring human approval.
    
    Args:
        run_id: Run identifier
        task_id: Task identifier
        approved: Whether task is approved
        req: FastAPI request object
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        Approval confirmation
        
    Raises:
        HTTPException: If run not found or unauthorized
    """
    from app.db.redis import get_redis
    
    run = await run_service.get_run(db, run_id, current_user.workspace_id)
    
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Run not found"
        )
    
    redis = await get_redis()
    approval_key = f"approval:{task_id}"
    approval_value = "approved" if approved else "rejected"
    
    await redis.set(approval_key, approval_value, ex=60)
    
    # Audit log
    await audit_logger.log(
        db=db,
        workspace_id=str(current_user.workspace_id),
        user_id=str(current_user.id),
        action="task.approval",
        resource_type="task",
        resource_id=task_id,
        details={"run_id": str(run_id), "approved": approved},
        ip_address=req.client.host if req.client else None
    )
    await db.commit()
    
    return {
        "task_id": task_id,
        "approved": approved,
        "message": f"Task {'approved' if approved else 'rejected'}"
    }
