"""Memory management endpoints."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.db.user import User
from app.models.db.memory_entry import MemoryEntry
from app.models.schemas.memory import (
    MemorySearchRequest,
    MemorySearchResponse,
    MemoryListResponse,
    MemoryEntryResponse
)
from app.services import memory_service

router = APIRouter()


@router.get("/memory", response_model=MemoryListResponse)
async def list_memories(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> MemoryListResponse:
    """
    List workspace long-term memories with pagination.
    
    Args:
        page: Page number
        limit: Items per page
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        Paginated list of memories
    """
    memories = await memory_service.list_memories(
        db,
        str(current_user.workspace_id),
        page,
        limit
    )
    
    count_result = await db.execute(
        select(func.count(MemoryEntry.id))
        .where(MemoryEntry.workspace_id == current_user.workspace_id)
    )
    total = count_result.scalar_one()
    
    return MemoryListResponse(
        memories=[MemoryEntryResponse.model_validate(m) for m in memories],
        total=total
    )


@router.post("/memory/search", response_model=MemorySearchResponse)
async def search_memories(
    request: MemorySearchRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> MemorySearchResponse:
    """
    Semantic search memories by query.
    
    Args:
        request: Search request with query and top_k
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        Search results
    """
    memories = await memory_service.search_memories(
        db,
        str(current_user.workspace_id),
        request.query,
        request.top_k
    )
    
    return MemorySearchResponse(
        results=[MemoryEntryResponse.model_validate(m) for m in memories],
        query=request.query
    )


@router.delete("/memory/{memory_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_memory(
    memory_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> None:
    """
    Delete a specific memory.
    
    Args:
        memory_id: Memory entry ID
        current_user: Current authenticated user
        db: Database session
        
    Raises:
        HTTPException: If memory not found or unauthorized
    """
    deleted = await memory_service.delete_memory(
        db,
        str(memory_id),
        str(current_user.workspace_id)
    )
    
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Memory not found"
        )
    
    await db.commit()


@router.delete("/memory", status_code=status.HTTP_204_NO_CONTENT)
async def clear_all_memories(
    confirm: bool = Query(False, description="Must be true to confirm deletion"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> None:
    """
    Clear ALL memories for workspace (requires confirm=true).
    
    Args:
        confirm: Must be true to proceed
        current_user: Current authenticated user
        db: Database session
        
    Raises:
        HTTPException: If confirm not true
    """
    if not confirm:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Must set confirm=true to clear all memories"
        )
    
    result = await db.execute(
        select(MemoryEntry).where(
            MemoryEntry.workspace_id == current_user.workspace_id
        )
    )
    memories = result.scalars().all()
    
    for memory in memories:
        await db.delete(memory)
    
    await db.commit()
