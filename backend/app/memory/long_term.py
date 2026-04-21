"""Long-term memory using pgvector."""
import os
from typing import List, Optional, Dict, Any
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db.memory_entry import MemoryEntry


class LongTermMemory:
    """Long-term semantic memory using pgvector."""
    
    def __init__(self):
        """Initialize long-term memory."""
        self.embedding_model = "text-embedding-3-small"
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
    
    async def _generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for text using OpenAI.
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector
        """
        if not self.openai_api_key:
            return [0.0] * 1536
        
        try:
            from openai import AsyncOpenAI
            
            client = AsyncOpenAI(api_key=self.openai_api_key)
            response = await client.embeddings.create(
                model=self.embedding_model,
                input=text
            )
            
            return response.data[0].embedding
            
        except ImportError:
            print("[LongTermMemory] OpenAI package not installed, using zero vector")
            return [0.0] * 1536
            
        except Exception as e:
            print(f"[LongTermMemory] Error generating embedding: {e}")
            return [0.0] * 1536
    
    async def store(
        self,
        db: AsyncSession,
        workspace_id: str,
        content: str,
        metadata: Dict[str, Any],
        run_id: Optional[str] = None
    ) -> str:
        """
        Store content in long-term memory with embedding.
        
        Args:
            db: Database session
            workspace_id: Workspace identifier
            content: Content to store
            metadata: Additional metadata
            run_id: Optional run identifier
            
        Returns:
            Memory entry ID
        """
        embedding = await self._generate_embedding(content)
        
        memory_entry = MemoryEntry(
            workspace_id=workspace_id,
            run_id=run_id,
            content=content,
            embedding=embedding,
            metadata=metadata
        )
        
        db.add(memory_entry)
        await db.flush()
        await db.refresh(memory_entry)
        
        return str(memory_entry.id)
    
    async def search(
        self,
        db: AsyncSession,
        workspace_id: str,
        query: str,
        top_k: int = 5
    ) -> List[MemoryEntry]:
        """
        Search memories using semantic similarity.
        
        Args:
            db: Database session
            workspace_id: Workspace identifier
            query: Search query
            top_k: Number of results to return
            
        Returns:
            List of memory entries
        """
        query_embedding = await self._generate_embedding(query)
        
        try:
            from pgvector.sqlalchemy import Vector
            
            result = await db.execute(
                select(MemoryEntry)
                .where(MemoryEntry.workspace_id == workspace_id)
                .order_by(MemoryEntry.embedding.cosine_distance(query_embedding))
                .limit(top_k)
            )
            
            memories = result.scalars().all()
            return list(memories)
            
        except ImportError:
            print("[LongTermMemory] pgvector not available, returning recent memories")
            result = await db.execute(
                select(MemoryEntry)
                .where(MemoryEntry.workspace_id == workspace_id)
                .order_by(MemoryEntry.created_at.desc())
                .limit(top_k)
            )
            return list(result.scalars().all())
    
    async def delete(
        self,
        db: AsyncSession,
        memory_id: str,
        workspace_id: str
    ) -> bool:
        """
        Delete a memory entry.
        
        Args:
            db: Database session
            memory_id: Memory entry ID
            workspace_id: Workspace identifier for authorization
            
        Returns:
            True if deleted, False if not found
        """
        result = await db.execute(
            select(MemoryEntry).where(
                MemoryEntry.id == memory_id,
                MemoryEntry.workspace_id == workspace_id
            )
        )
        memory = result.scalar_one_or_none()
        
        if not memory:
            return False
        
        await db.delete(memory)
        await db.flush()
        return True
    
    async def list_memories(
        self,
        db: AsyncSession,
        workspace_id: str,
        page: int = 1,
        limit: int = 20
    ) -> List[MemoryEntry]:
        """
        List memories for a workspace.
        
        Args:
            db: Database session
            workspace_id: Workspace identifier
            page: Page number
            limit: Items per page
            
        Returns:
            List of memory entries
        """
        offset = (page - 1) * limit
        
        result = await db.execute(
            select(MemoryEntry)
            .where(MemoryEntry.workspace_id == workspace_id)
            .order_by(MemoryEntry.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        
        return list(result.scalars().all())
