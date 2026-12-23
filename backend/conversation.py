from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from threading import Lock
from typing import Dict, List, Optional


@dataclass
class ConversationTurn:
    question: str
    sql: Optional[str]
    explanation: Optional[str]
    columns: List[str] = field(default_factory=list)
    row_count: int = 0
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())


class ConversationMemory:
    """Thread-safe in-memory conversation store keyed by session_id."""

    def __init__(self, max_turns_per_session: int = 10) -> None:
        self._sessions: Dict[str, List[ConversationTurn]] = defaultdict(list)
        self._max_turns = max_turns_per_session
        self._lock = Lock()

    def add_turn(self, session_id: str, turn: ConversationTurn) -> None:
        with self._lock:
            history = self._sessions[session_id]
            history.append(turn)
            if len(history) > self._max_turns:
                self._sessions[session_id] = history[-self._max_turns :]

    def get_history(self, session_id: str) -> List[ConversationTurn]:
        with self._lock:
            return list(self._sessions.get(session_id, []))

    def reset_session(self, session_id: str) -> None:
        with self._lock:
            self._sessions.pop(session_id, None)

    def format_context_for_prompt(self, session_id: str, last_n: int = 5) -> str:
        turns = self.get_history(session_id)[-last_n:]
        if not turns:
            return "No prior conversation context."

        lines: List[str] = ["Recent conversation history (most recent last):"]
        for idx, t in enumerate(turns, start=1):
            lines.append(f"\nTurn {idx}:")
            lines.append(f"  User Question: {t.question}")
            if t.sql:
                lines.append(f"  Generated SQL: {t.sql}")
            if t.columns:
                lines.append(f"  Result Columns: {', '.join(t.columns)} ({t.row_count} rows)")
        return "\n".join(lines)


conversation_memory = ConversationMemory()
