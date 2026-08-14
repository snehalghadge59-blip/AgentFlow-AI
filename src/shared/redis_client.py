"""Redis client with resilient fallback for local tests and caching."""

import json
import logging
import os
from typing import Any, Optional

import redis

logger = logging.getLogger(__name__)

REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")

_redis_client: Optional[redis.Redis] = None
_redis_initialized: bool = False
_in_memory_cache: dict[str, str] = {}


def get_redis_client() -> Optional[redis.Redis]:
    """Get or create the Redis client with graceful error handling."""
    global _redis_client, _redis_initialized
    if not _redis_initialized:
        _redis_initialized = True
        try:
            client = redis.from_url(REDIS_URL, decode_responses=True, socket_connect_timeout=0.5)
            client.ping()
            _redis_client = client
        except Exception as e:
            logger.debug(f"Redis not available, using in-memory store: {e}")
            _redis_client = None
    return _redis_client


def get_workspace_key(task_id: str) -> str:
    return f"task:{task_id}:workspace"


def save_to_workspace(task_id: str, data: dict[str, Any]) -> None:
    """Save data to task workspace (Redis or in-memory fallback)."""
    key = get_workspace_key(task_id)
    existing = get_from_workspace(task_id) or {}
    existing.update(data)
    json_str = json.dumps(existing)
    
    client = get_redis_client()
    if client:
        try:
            client.set(key, json_str)
            client.expire(key, 86400)
            return
        except Exception as e:
            logger.warning(f"Redis write error, fallback to memory: {e}")
    
    _in_memory_cache[key] = json_str


def get_from_workspace(task_id: str) -> dict[str, Any] | None:
    """Get data from task workspace (Redis or in-memory fallback)."""
    key = get_workspace_key(task_id)
    client = get_redis_client()
    if client:
        try:
            data = client.get(key)
            if data is not None:
                return json.loads(data)
        except Exception as e:
            logger.warning(f"Redis read error, fallback to memory: {e}")
    
    data = _in_memory_cache.get(key)
    if data is not None:
        return json.loads(data)
    return None


def delete_workspace(task_id: str) -> None:
    """Delete task workspace."""
    key = get_workspace_key(task_id)
    client = get_redis_client()
    if client:
        try:
            client.delete(key)
        except Exception:
            pass
    _in_memory_cache.pop(key, None)


def workspace_exists(task_id: str) -> bool:
    """Check if task workspace exists."""
    key = get_workspace_key(task_id)
    client = get_redis_client()
    if client:
        try:
            return client.exists(key) > 0
        except Exception:
            pass
    return key in _in_memory_cache
