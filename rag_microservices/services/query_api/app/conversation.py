import json
import uuid
from typing import List, Dict
import redis

from .config import get_settings


_settings = get_settings()
redis_client = redis.Redis(
    host=_settings.REDIS_HOST,
    port=_settings.REDIS_PORT,
    db=_settings.REDIS_DB,
    decode_responses=True,
)


def new_conversation_id() -> str:
    return str(uuid.uuid4())


def _key(conversation_id: str) -> str:
    return f"rag:conversation:{conversation_id}"


def get_history(conversation_id: str) -> List[Dict[str, str]]:
    entries = redis_client.lrange(_key(conversation_id), 0, -1)
    history: List[Dict[str, str]] = []
    for entry in entries:
        try:
            history.append(json.loads(entry))
        except json.JSONDecodeError:
            continue
    return history


def append_entry(conversation_id: str, question: str, answer: str) -> None:
    payload = json.dumps({"question": question, "answer": answer})
    redis_client.rpush(_key(conversation_id), payload)
    redis_client.ltrim(
        _key(conversation_id),
        max(0, redis_client.llen(_key(conversation_id)) - _settings.CONV_HISTORY_MAX_TURNS),
        -1,
    )
    redis_client.expire(_key(conversation_id), _settings.CONV_HISTORY_TTL)
