"""Memory service for managing short-term and long-term memory."""
from typing import List

from sqlalchemy.ext.asyncio import AsyncSession

from app.memory.long_term import LongTermMemory
from app.memory.summarizer import MemorySummarizer
from app.models.db.memory_entry import MemoryEntry


async def get_relevant_context(
    db: AsyncSession,
    workspace_id: str,
    goal: str
) -> str:
    """
    Get relevant context from long-term memory for a goal.
    
    Args:
        db: Database session
        workspace_id: Workspace identifier
        goal: User's goal
        
    Returns:
        Formatted context string
    """
    long_term = LongTermMemory()
    
    memories = await long_term.search(db, workspace_id, goal, top_k=3)
    
    if not memories:
        return ""
    
    context_parts = ["# Relevant Past Context\n"]
    for i, memory in enumerate(memories, 1):
        context_parts.append(f"\n## Memory {i}")
        context_parts.append(memory.content)
    
    return "\n".join(context_parts)


async def save_run_to_memory(
    db: AsyncSession,
    run_id: str,
    workspace_id: str,
    goal: str,
    output: str
) -> None:
    """
    Save completed run summary to long-term memory.
    
    Args:
        db: Database session
        run_id: Run identifier
        workspace_id: Workspace identifier
        goal: Original goal
        output: Final output
    """
    summarizer = MemorySummarizer()
    long_term = LongTermMemory()
    
    summary = await summarizer.summarize_run_to_long_term(
        run_id,
        workspace_id,
        goal,
        output
    )
    
    await long_term.store(
        db,
        workspace_id,
        summary,
        metadata={
            "run_id": run_id,
            "goal": goal,
            "type": "run_summary"
        },
        run_id=run_id
    )
    
    await db.commit()


async def list_memories(
    db: AsyncSession,
    workspace_id: str,
    page: int,
    limit: int
) -> List[MemoryEntry]:
    """
    List memories for workspace.
    
    Args:
        db: Database session
        workspace_id: Workspace identifier
        page: Page number
        limit: Items per page
        
    Returns:
        List of memory entries
    """
    long_term = LongTermMemory()
    return await long_term.list_memories(db, workspace_id, page, limit)


async def search_memories(
    db: AsyncSession,
    workspace_id: str,
    query: str,
    top_k: int
) -> List[MemoryEntry]:
    """
    Search memories semantically.
    
    Args:
        db: Database session
        workspace_id: Workspace identifier
        query: Search query
        top_k: Number of results
        
    Returns:
        List of memory entries
    """
    long_term = LongTermMemory()
    return await long_term.search(db, workspace_id, query, top_k)


async def delete_memory(
    db: AsyncSession,
    memory_id: str,
    workspace_id: str
) -> bool:
    """
    Delete a memory entry.
    
    Args:
        db: Database session
        memory_id: Memory entry ID
        workspace_id: Workspace identifier
        
    Returns:
        True if deleted, False if not found
    """
    long_term = LongTermMemory()
    return await long_term.delete(db, memory_id, workspace_id)
