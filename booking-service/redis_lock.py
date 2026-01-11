import redis
import time
import uuid
from flask import current_app

class DistributedLock:
    def __init__(self, redis_url):
        self.redis_client = redis.from_url(redis_url)
    
    def acquire_lock(self, resource_id, ttl=5):
        """
        Acquire distributed lock for a resource.
        
        Args:
            resource_id: Unique identifier (e.g., "studio:5:2026-01-20T10:00")
            ttl: Lock timeout in seconds
        
        Returns:
            lock_id if acquired, None otherwise
        """
        lock_id = str(uuid.uuid4())
        lock_key = f"lock:{resource_id}"
        
        # SET NX EX = Set if Not eXists with EXpiration
        acquired = self.redis_client.set(
            lock_key, 
            lock_id, 
            nx=True,  # Only set if key doesn't exist
            ex=ttl    # Expire after ttl seconds
        )
        
        return lock_id if acquired else None
    
    def release_lock(self, resource_id, lock_id):
        """
        Release lock only if we own it (prevent releasing someone else's lock).
        """
        lock_key = f"lock:{resource_id}"
        
        # Lua script for atomic check-and-delete
        lua_script = """
        if redis.call("get", KEYS[1]) == ARGV[1] then
            return redis.call("del", KEYS[1])
        else
            return 0
        end
        """
        
        result = self.redis_client.eval(lua_script, 1, lock_key, lock_id)
        return bool(result)
