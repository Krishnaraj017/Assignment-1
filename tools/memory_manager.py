import redis
import json
import os
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from model.models import ConversationMessage


class MemoryManager:
    """Manages conversation history using Redis for long-term memory"""

    def __init__(self):
        self.redis_client = redis.Redis(
            host='redis-11505.c276.us-east-1-2.ec2.redns.redis-cloud.com',
            port=11505,
            decode_responses=True,
            username="default",
            password=os.getenv("REDIS_PASSWORD"),
            socket_connect_timeout=5,
            socket_timeout=5,
            retry_on_timeout=True
        )
        self._test_connection()

    def _test_connection(self):
        """Test Redis connection"""
        try:
            self.redis_client.ping()
            print("✓ Redis connection successful")
        except Exception as e:
            print(f"✗ Redis connection failed: {e}")
            raise

    def _get_session_key(self, session_id: str) -> str:
        """Generate Redis key for session"""
        return f"chat_session:{session_id}"

    def _get_summary_key(self, session_id: str) -> str:
        """Generate Redis key for session summary"""
        return f"chat_summary:{session_id}"

    def add_message(self, session_id: str, role: str, content: str) -> None:
        """Add a message to conversation history"""
        message = ConversationMessage(
            role=role,
            content=content,
            session_id=session_id,
            timestamp=datetime.now()
        )

        key = self._get_session_key(session_id)
        message_json = json.dumps({
            "role": message.role,
            "content": message.content,
            "timestamp": message.timestamp.isoformat()
        })

        # Add to Redis list
        self.redis_client.rpush(key, message_json)

        # Set expiration (30 days)
        self.redis_client.expire(key, 60 * 60 * 24 * 30)

    def get_conversation_history(self, session_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        """Retrieve conversation history for a session"""
        key = self._get_session_key(session_id)

        # Get last N messages
        messages = self.redis_client.lrange(key, -limit, -1)

        history = []
        for msg in messages:
            try:
                history.append(json.loads(msg))
            except json.JSONDecodeError:
                continue

        return history

    def get_formatted_history(self, session_id: str, limit: int = 10) -> str:
        """Get formatted conversation history for LLM context"""
        history = self.get_conversation_history(session_id, limit)

        if not history:
            return "No previous conversation history."

        formatted = "Previous conversation:\n"
        for msg in history:
            role = msg.get("role", "unknown")
            content = msg.get("content", "")
            formatted += f"{role.upper()}: {content}\n"

        return formatted

    def save_summary(self, session_id: str, summary: str) -> None:
        """Save conversation summary"""
        key = self._get_summary_key(session_id)
        self.redis_client.set(key, summary)
        self.redis_client.expire(key, 60 * 60 * 24 * 30)

    def get_summary(self, session_id: str) -> Optional[str]:
        """Get conversation summary"""
        key = self._get_summary_key(session_id)
        return self.redis_client.get(key)

    def clear_session(self, session_id: str) -> None:
        """Clear conversation history for a session"""
        session_key = self._get_session_key(session_id)
        summary_key = self._get_summary_key(session_id)

        self.redis_client.delete(session_key)
        self.redis_client.delete(summary_key)

    def get_context_for_llm(self, session_id: str) -> str:
        """Get context including summary and recent history"""
        summary = self.get_summary(session_id)
        recent_history = self.get_formatted_history(session_id, limit=6)

        context = ""
        if summary:
            context += f"Session Summary: {summary}\n\n"

        if recent_history and recent_history != "No previous conversation history.":
            context += recent_history

        return context if context else "This is a new conversation."
