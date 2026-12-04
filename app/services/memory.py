import json
from redis import Redis
from app.core.config import get_settings

class ChatMemory:
    def __init__(self) -> None:
        settings = get_settings()
        self.client = Redis.from_url(settings.redis_url, decode_responses=True)
        self.ttl = settings.redis_ttl_seconds
        self.max_messages = settings.chat_history_turns * 2

    def get(self, session_id: str) -> list[dict[str, str]]:
        raw = self.client.get(f"chat:{session_id}")
        return json.loads(raw) if raw else []

    def save(self, session_id: str, messages: list[dict[str, str]]) -> None:
        self.client.setex(f"chat:{session_id}", self.ttl, json.dumps(messages[-self.max_messages:]))
