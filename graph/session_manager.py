import json
from datetime import datetime
from typing import Optional
# from config.db_connection import get_connection
# from config.redis_connection import redis_client
from graph.state_schema import SessionState


# Session Manager with Redis Cache + MySQL Backup
# ------------------------------------------------------

import json
from datetime import datetime
from typing import Optional
# from config.db_connection import get_connection
from config.redis_connection import redis_client
from graph.state_schema import SessionState


CACHE_TTL = 1800  # 30 minutes cache time


def load_session(user_id: str) -> Optional[SessionState]:
    """
    Load the latest session for a given user_id from Redis only.
    """
    try:
        # Redis key
        cache_key = f"session:{user_id}"
        cached_data = redis_client.get(cache_key)

        if cached_data:
            # لو موجود بالكاش، حوّل من JSON لكائن SessionState
            data = json.loads(cached_data)
            return _dict_to_state(data)

        # إذا مش موجود بالكاش، ارجع None
        return None

    except Exception as e:
        print(f"[Redis] Error loading session for {user_id}: {e}")
        return None



def save_session(state: SessionState):
    """
    Save session to Redis only.
    """
    try:
        user_id = state.user.get("id")
        cache_key = f"session:{user_id}"

        # Save to Redis
        redis_client.setex(
            cache_key, 
            CACHE_TTL, 
            json.dumps(state.to_dict(), ensure_ascii=False)
        )

    except Exception as e:
        print(f"[Redis] Save session error for {user_id}: {e}")


def _dict_to_state(data: dict) -> SessionState:
    """Helper to rebuild SessionState from JSON."""
    s = SessionState()
    s.user = data.get("user") if isinstance(data.get("user"), dict) else {"id": None, "name": None}
    s.message = data.get("message") if isinstance(data.get("message"), dict) else {"text": ""}
    s.order_info = data.get("order_info") if isinstance(data.get("order_info"), dict) else {}
    s.product = data.get("product") if isinstance(data.get("product"), dict) else {}
    s.delivery = data.get("delivery") if isinstance(data.get("delivery"), dict) else {}
    s.nlu = data.get("nlu") if isinstance(data.get("nlu"), dict) else {}
    s.context = data.get("context") if isinstance(data.get("context"), dict) else {}
    s.dialog = data.get("dialog") if isinstance(data.get("dialog"), list) else []
    s.meta = data.get("meta") if isinstance(data.get("meta"), dict) else {}
    return s
