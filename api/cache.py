"""
Caching utilities for API responses
Supports Redis and in-memory fallback
"""
import json
import hashlib
from typing import Optional, Any
from datetime import datetime, timedelta
import asyncio
from functools import wraps


class CacheManager:
    """
    High-performance cache manager with Redis support
    Falls back to in-memory cache if Redis is unavailable
    """
    
    def __init__(self, redis_url: Optional[str] = None):
        self.redis_url = redis_url
        self.redis_client = None
        self.in_memory_cache = {}
        self.cache_stats = {"hits": 0, "misses": 0}
        self._initialize_redis()
    
    def _initialize_redis(self):
        """Initialize Redis connection with connection pooling"""
        if not self.redis_url:
            print("⚠️  No Redis URL provided, using in-memory cache")
            return
        
        try:
            import redis.asyncio as redis
            self.redis_client = redis.from_url(
                self.redis_url,
                encoding="utf-8",
                decode_responses=True,
                max_connections=10  # Connection pool size
            )
            print("✓ Redis cache initialized")
        except ImportError:
            print("⚠️  Redis not installed, using in-memory cache")
        except Exception as e:
            print(f"⚠️  Redis connection failed: {e}, using in-memory cache")
    
    def _generate_cache_key(self, prefix: str, *args, **kwargs) -> str:
        """Generate a consistent cache key"""
        key_data = f"{prefix}:{json.dumps(args)}:{json.dumps(kwargs, sort_keys=True)}"
        return hashlib.md5(key_data.encode()).hexdigest()
    
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        # Try Redis first
        if self.redis_client:
            try:
                value = await self.redis_client.get(key)
                if value:
                    self.cache_stats["hits"] += 1
                    return json.loads(value)
            except Exception as e:
                print(f"Redis get error: {e}")
        
        # Fallback to in-memory
        if key in self.in_memory_cache:
            entry = self.in_memory_cache[key]
            if entry["expires_at"] > datetime.utcnow():
                self.cache_stats["hits"] += 1
                return entry["value"]
            else:
                del self.in_memory_cache[key]
        
        self.cache_stats["misses"] += 1
        return None
    
    async def set(self, key: str, value: Any, ttl: int = 300):
        """Set value in cache with TTL (seconds)"""
        # Try Redis first
        if self.redis_client:
            try:
                await self.redis_client.setex(
                    key,
                    ttl,
                    json.dumps(value)
                )
                return
            except Exception as e:
                print(f"Redis set error: {e}")
        
        # Fallback to in-memory
        self.in_memory_cache[key] = {
            "value": value,
            "expires_at": datetime.utcnow() + timedelta(seconds=ttl)
        }
        
        # Simple cleanup for in-memory cache
        if len(self.in_memory_cache) > 1000:
            self._cleanup_memory_cache()
    
    def _cleanup_memory_cache(self):
        """Remove expired entries from memory cache"""
        now = datetime.utcnow()
        expired_keys = [
            key for key, entry in self.in_memory_cache.items()
            if entry["expires_at"] <= now
        ]
        for key in expired_keys:
            del self.in_memory_cache[key]
    
    async def delete(self, key: str):
        """Delete key from cache"""
        if self.redis_client:
            try:
                await self.redis_client.delete(key)
            except Exception:
                pass
        
        if key in self.in_memory_cache:
            del self.in_memory_cache[key]
    
    async def clear(self):
        """Clear all cache"""
        if self.redis_client:
            try:
                await self.redis_client.flushdb()
            except Exception:
                pass
        self.in_memory_cache.clear()
    
    def get_stats(self) -> dict:
        """Get cache statistics"""
        total = self.cache_stats["hits"] + self.cache_stats["misses"]
        hit_rate = (self.cache_stats["hits"] / total * 100) if total > 0 else 0
        
        return {
            "hits": self.cache_stats["hits"],
            "misses": self.cache_stats["misses"],
            "hit_rate": f"{hit_rate:.2f}%",
            "backend": "redis" if self.redis_client else "in-memory",
            "memory_entries": len(self.in_memory_cache)
        }


def cached(ttl: int = 300, key_prefix: str = "cache"):
    """
    Decorator for caching async function results
    
    Usage:
        @cached(ttl=600, key_prefix="users")
        async def get_users():
            return await expensive_operation()
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Get cache manager from app state
            cache: Optional[CacheManager] = getattr(func, "_cache_manager", None)
            if not cache:
                return await func(*args, **kwargs)
            
            # Generate cache key
            cache_key = cache._generate_cache_key(
                f"{key_prefix}:{func.__name__}",
                *args,
                **kwargs
            )
            
            # Try to get from cache
            cached_value = await cache.get(cache_key)
            if cached_value is not None:
                return cached_value
            
            # Execute function and cache result
            result = await func(*args, **kwargs)
            await cache.set(cache_key, result, ttl=ttl)
            
            return result
        
        return wrapper
    return decorator
