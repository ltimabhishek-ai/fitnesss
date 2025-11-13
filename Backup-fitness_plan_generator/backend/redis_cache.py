import os, json, time
from typing import Optional, Dict, Any
import redis

REDIS_HOST = os.environ.get("REDIS_HOST", "localhost")
REDIS_PORT = int(os.environ.get("REDIS_PORT", "6379"))
REDIS_DB = int(os.environ.get("REDIS_DB", "0"))
TTL_SECONDS = int(os.environ.get("CACHE_TTL_SECONDS", "3600"))

_redis = None

def _get_client():
    global _redis
    if _redis is None:
        _redis = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=REDIS_DB, decode_responses=True)
    return _redis

def get_cached_plan(key: str) -> Optional[Dict[str, Any]]:
    r = _get_client()
    val = r.get(f"plan:{key}")
    if val:
        try:
            return json.loads(val)
        except:
            return None
    return None

def cache_plan(key: str, data: Dict[str, Any]):
    r = _get_client()
    r.setex(f"plan:{key}", TTL_SECONDS, json.dumps(data))

def get_progress(user_id: str) -> Dict[str, Any]:
    r = _get_client()
    val = r.get(f"user_progress:{user_id}")
    if val:
        return json.loads(val)
    return {"total_sessions": 0, "total_minutes": 0, "total_calories": 0.0, "history": []}

def update_progress(user_id: str, entry: Dict[str, Any]) -> Dict[str, Any]:
    prog = get_progress(user_id)
    prog["history"].append(entry)
    prog["total_sessions"] += 1
    prog["total_minutes"] += int(entry.get("duration_min", 0))
    prog["total_calories"] += float(entry.get("calories", 0.0))
    r = _get_client()
    r.set(f"user_progress:{user_id}", json.dumps(prog))
    return prog
