"""Redis client configuration and management."""
from typing import Optional

import redis.asyncio as aioredis
from redis.asyncio import Redis

from app.core.config import settings


class RedisClient:
    """Singleton Redis client manager."""
    
    _instance: Optional[Redis] = None
    
    @classmethod
    async def connect(cls) -> Redis:
        """
        Connect to Redis and return client instance.
        
        Returns:
            Redis client instance
        """
        if cls._instance is None:
            cls._instance = await aioredis.from_url(
                settings.redis_url,
                encoding="utf-8",
                decode_responses=True,
                max_connections=10
            )
        return cls._instance
    
    @classmethod
    async def close(cls) -> None:
        """Close Redis connection."""
        if cls._instance is not None:
            await cls._instance.close()
            cls._instance = None
    
    @classmethod
    def get_client(cls) -> Optional[Redis]:
        """
        Get the current Redis client instance.
        
        Returns:
            Redis client if connected, None otherwise
        """
        return cls._instance


async def get_redis() -> Redis:
    """
    Dependency for getting Redis client.
    
    Returns:
        Redis client instance
        
    Raises:
        RuntimeError: If Redis is not connected
    """
    client = RedisClient.get_client()
    if client is None:
        raise RuntimeError("Redis is not connected")
    return client
