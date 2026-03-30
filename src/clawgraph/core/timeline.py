from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class TimelineItem:
    kind: str
    ref_id: str
    payload: dict[str, Any] = field(default_factory=dict)


class SessionTimeline:
    def __init__(self) -> None:
        self._items: dict[str, list[TimelineItem]] = {}

    def append(self, session_id: str, item: TimelineItem) -> None:
        self._items.setdefault(session_id, []).append(item)

    def list(self, session_id: str) -> list[TimelineItem]:
        return list(self._items.get(session_id, []))
