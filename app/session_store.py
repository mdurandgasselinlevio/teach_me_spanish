from threading import Lock
from uuid import uuid4

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage


class SessionStore:
    """In-memory chat history per session. Cleared on server restart."""

    def __init__(self) -> None:
        self._sessions: dict[str, list[BaseMessage]] = {}
        self._session_lessons: dict[str, str] = {}
        self._lock = Lock()

    def new_session_id(self) -> str:
        return str(uuid4())

    def get_history(self, session_id: str) -> list[BaseMessage]:
        with self._lock:
            return list(self._sessions.get(session_id, []))

    def ensure_session(self, session_id: str) -> None:
        with self._lock:
            self._sessions.setdefault(session_id, [])

    def get_session_lesson(self, session_id: str) -> str | None:
        with self._lock:
            return self._session_lessons.get(session_id)

    def set_session_lesson(self, session_id: str, lesson_key: str) -> None:
        with self._lock:
            self._sessions.setdefault(session_id, [])
            self._session_lessons[session_id] = lesson_key

    def append_exchange(
        self, session_id: str, user_text: str, assistant_text: str
    ) -> None:
        with self._lock:
            msgs = self._sessions.setdefault(session_id, [])
            msgs.append(HumanMessage(content=user_text))
            msgs.append(AIMessage(content=assistant_text))

    def append_professor_message(self, session_id: str, assistant_text: str) -> None:
        with self._lock:
            msgs = self._sessions.setdefault(session_id, [])
            msgs.append(AIMessage(content=assistant_text))

    def set_history(self, session_id: str, messages: list[BaseMessage]) -> None:
        with self._lock:
            self._sessions[session_id] = list(messages)


store = SessionStore()
