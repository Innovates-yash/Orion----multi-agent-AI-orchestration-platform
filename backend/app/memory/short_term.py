"""Short-term memory using Redis."""
from dataclasses import dataclass
from datetime import datetime
from typing import List
import json

from redis.asyncio import Redis


@dataclass
class Message:
    """Message in conversation history."""
    
    role: str
    content: str
    timestamp: str


class ShortTermMemory:
    """Short-term session memory stored in Redis."""
    
    TTL_SECONDS = 86400  # 24 hours
    
    def __init__(self, redis_client: Redis):
        """
        Initialize short-term memory.
        
        Args:
            redis_client: Redis client instance
        """
        self.redis = redis_client
    
    def _get_key(self, run_id: str) -> str:
        """
        Get Redis key for run.
        
        Args:
            run_id: Run identifier
            
        Returns:
            Redis key
        """
        return f"memory:short_term:{run_id}"
    
    async def add_message(self, run_id: str, role: str, content: str) -> None:
        """
        Add a message to conversation history.
        
        Args:
            run_id: Run identifier
            role: Message role (user, assistant, system)
            content: Message content
        """
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        key = self._get_key(run_id)
        await self.redis.rpush(key, json.dumps(message))
        await self.redis.expire(key, self.TTL_SECONDS)
    
    async def get_history(self, run_id: str) -> List[Message]:
        """
        Get conversation history for a run.
        
        Args:
            run_id: Run identifier
            
        Returns:
            List of messages
        """
        key = self._get_key(run_id)
        messages_json = await self.redis.lrange(key, 0, -1)
        
        messages = []
        for msg_json in messages_json:
            msg_data = json.loads(msg_json)
            messages.append(Message(
                role=msg_data["role"],
                content=msg_data["content"],
                timestamp=msg_data["timestamp"]
            ))
        
        return messages
    
    async def clear(self, run_id: str) -> None:
        """
        Clear conversation history for a run.
        
        Args:
            run_id: Run identifier
        """
        key = self._get_key(run_id)
        await self.redis.delete(key)
    
    async def get_token_count(self, run_id: str) -> int:
        """
        Estimate token count in conversation history.
        
        Args:
            run_id: Run identifier
            
        Returns:
            Estimated token count
        """
        messages = await self.get_history(run_id)
        
        total_chars = sum(len(msg.content) for msg in messages)
        estimated_tokens = total_chars // 4
        
        return estimated_tokens
