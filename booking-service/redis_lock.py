import redis
import time
import uuid
from flask import current_app

class DistributedLock:
    def __init__(self, redis_url):
        self.redis_client = redis.from_url(redis_url)
    
    def acquire_lock(self, resource_id, ttl=5):
        lock_id = str(uuid.uuid4())
        lock_key = f"lock:{resource_id}"
        
        acquired = self.redis_client.set(
            lock_key, 
            lock_id, 
            nx=True,
            ex=ttl
        )
        
        return lock_id if acquired else None
    
    def release_lock(self, resource_id, lock_id):
        lock_key = f"lock:{resource_id}"
        return self.redis_client.delete(lock_key) > 0