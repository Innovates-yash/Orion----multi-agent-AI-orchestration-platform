"""Agent run service for managing workflow executions."""
import asyncio
from datetime import datetime
from typing import List, Tuple, Optional
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.db.agent_run import AgentRun
from app.models.db.task import Task
from app.models.db.user import User
from app.agents.state import TaskNode
from app.agents.orchestrator import AgentOrchestrator


async def create_run(db: AsyncSession, user: User, goal: str) -> AgentRun:
    """
    Create a new agent run and start orchestration.
    
    Args:
        db: Database session
        user: User creating the run
        goal: User's goal description
        
    Returns:
        Created agent run
    """
    run = AgentRun(
        workspace_id=user.workspace_id,
        user_id=user.id,
        goal=goal,
        status="pending",
        started_at=datetime.utcnow()
    )
    db.add(run)
    await db.flush()
    await db.refresh(run)
    
    asyncio.create_task(_execute_run_async(str(run.id), goal, str(user.workspace_id)))
    
    return run


async def _execute_run_async(run_id: str, goal: str, workspace_id: str) -> None:
    """
    Execute agent run asynchronously in background.
    
    Args:
        run_id: Run identifier
        goal: User's goal
        workspace_id: Workspace identifier
    """
    from app.db.session import AsyncSessionLocal
    from app.services import memory_service
    
    orchestrator = AgentOrchestrator()
    
    try:
        final_state = await orchestrator.run_workflow(goal, run_id, workspace_id)
        
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(AgentRun).where(AgentRun.id == run_id)
            )
            run = result.scalar_one_or_none()
            
            if run:
                run.status = final_state["status"]
                if final_state.get("error"):
                    run.error_message = final_state["error"]
                if final_state["status"] in ["completed", "failed"]:
                    run.completed_at = datetime.utcnow()
                
                await save_tasks(db, run_id, final_state["tasks"])
                
                total_tokens = sum(
                    task.get("tokens_used", 0) 
                    for task in final_state["tasks"]
                )
                run.total_tokens_used = total_tokens
                
                await db.commit()
                
                if final_state["status"] == "completed":
                    final_output = "\n\n".join([
                        task.get("output", "") 
                        for task in final_state["tasks"]
                        if task.get("output")
                    ])
                    
                    await memory_service.save_run_to_memory(
                        db,
                        run_id,
                        workspace_id,
                        goal,
                        final_output
                    )
                
    except Exception as e:
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(AgentRun).where(AgentRun.id == run_id)
            )
            run = result.scalar_one_or_none()
            
            if run:
                run.status = "failed"
                run.error_message = str(e)
                run.completed_at = datetime.utcnow()
                await db.commit()


async def get_run(db: AsyncSession, run_id: UUID, workspace_id: UUID) -> Optional[AgentRun]:
    """
    Get agent run by ID with tasks.
    
    Args:
        db: Database session
        run_id: Run identifier
        workspace_id: Workspace identifier for authorization
        
    Returns:
        Agent run if found and authorized, None otherwise
    """
    result = await db.execute(
        select(AgentRun)
        .options(selectinload(AgentRun.tasks))
        .where(
            AgentRun.id == run_id,
            AgentRun.workspace_id == workspace_id
        )
    )
    return result.scalar_one_or_none()


async def list_runs(
    db: AsyncSession,
    workspace_id: UUID,
    page: int = 1,
    limit: int = 20
) -> Tuple[List[AgentRun], int]:
    """
    List agent runs for a workspace with pagination.
    
    Args:
        db: Database session
        workspace_id: Workspace identifier
        page: Page number (1-indexed)
        limit: Items per page
        
    Returns:
        Tuple of (runs list, total count)
    """
    offset = (page - 1) * limit
    
    result = await db.execute(
        select(AgentRun)
        .options(selectinload(AgentRun.tasks))
        .where(AgentRun.workspace_id == workspace_id)
        .order_by(AgentRun.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    runs = result.scalars().all()
    
    count_result = await db.execute(
        select(func.count(AgentRun.id))
        .where(AgentRun.workspace_id == workspace_id)
    )
    total = count_result.scalar_one()
    
    return list(runs), total


async def save_tasks(db: AsyncSession, run_id: str, tasks: List[TaskNode]) -> None:
    """
    Bulk insert or update tasks for a run.
    
    Args:
        db: Database session
        run_id: Run identifier
        tasks: List of task nodes to save
    """
    for task_node in tasks:
        task = Task(
            id=task_node["id"],
            run_id=run_id,
            title=task_node["title"],
            description=task_node["description"],
            agent_type=task_node["agent_type"],
            status=task_node["status"],
            depends_on=task_node["depends_on"],
            output=task_node.get("output")
        )
        db.add(task)
    
    await db.flush()


async def delete_run(db: AsyncSession, run_id: UUID, workspace_id: UUID) -> bool:
    """
    Delete an agent run.
    
    Args:
        db: Database session
        run_id: Run identifier
        workspace_id: Workspace identifier for authorization
        
    Returns:
        True if deleted, False if not found
    """
    result = await db.execute(
        select(AgentRun).where(
            AgentRun.id == run_id,
            AgentRun.workspace_id == workspace_id
        )
    )
    run = result.scalar_one_or_none()
    
    if not run:
        return False
    
    if run.status in ["running"]:
        run.status = "cancelled"
        run.completed_at = datetime.utcnow()
    else:
        await db.delete(run)
    
    await db.flush()
    return True
