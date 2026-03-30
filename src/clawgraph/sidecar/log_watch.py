from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable


MessageHandler = Callable[[str, dict, "MessageContext"], None]


@dataclass(slots=True)
class MessageContext:
    session_id: str | None = None
    session_key: str | None = None
    channel: str | None = None
    chat_id: str | None = None
    sender_id: str | None = None
    chat_type: str | None = None
    account_id: str | None = None


def _load_session_index(agent_id: str) -> dict[str, tuple[str, dict]]:
    sessions_file = Path(f"/Users/xiaoyatao/.openclaw/agents/{agent_id}/sessions/sessions.json")
    if not sessions_file.exists():
        return {}
    try:
        payload = json.loads(sessions_file.read_text())
    except json.JSONDecodeError:
        return {}
    index: dict[str, tuple[str, dict]] = {}
    for key, entry in payload.items():
        if not isinstance(entry, dict):
            continue
        session_id = entry.get("sessionId")
        if isinstance(session_id, str):
            index[session_id] = (key, entry)
    return index


def iter_session_files(agent_id: str) -> list[Path]:
    base = Path(f"/Users/xiaoyatao/.openclaw/agents/{agent_id}/sessions")
    if not base.exists():
        return []
    files: list[Path] = []
    for path in base.iterdir():
        if path.name.endswith(".jsonl") and not path.name.endswith(".jsonl.lock"):
            if path.name == "sessions.json":
                continue
            files.append(path)
    return files


def watch_messages(
    agent_id: str,
    handler: MessageHandler,
    poll_interval: float = 1.0,
    allow_bot_messages: bool = False,
) -> None:
    offsets: dict[Path, int] = {}
    while True:
        session_index = _load_session_index(agent_id)
        for path in iter_session_files(agent_id):
            last = offsets.get(path, 0)
            size = path.stat().st_size
            if size < last:
                last = 0
            if size == last:
                continue
            with path.open("r", encoding="utf-8") as f:
                f.seek(last)
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        record = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    ctx = _context_for_path(path, session_index)
                    _handle_record(handler, record, ctx, allow_bot_messages)
                offsets[path] = f.tell()
        time.sleep(poll_interval)

def _context_for_path(path: Path, index: dict[str, tuple[str, dict]]) -> MessageContext:
    session_id = path.stem
    entry_tuple = index.get(session_id)
    ctx = MessageContext(session_id=session_id)
    if not entry_tuple:
        return ctx
    session_key, entry = entry_tuple
    origin = entry.get("origin") if isinstance(entry, dict) else {}
    delivery = entry.get("deliveryContext") if isinstance(entry, dict) else {}
    ctx.session_key = session_key
    ctx.channel = delivery.get("channel") or origin.get("provider")
    ctx.chat_type = origin.get("chatType")
    ctx.account_id = origin.get("accountId") or delivery.get("accountId")
    origin_from = origin.get("from")
    origin_to = origin.get("to")
    if isinstance(origin_from, str) and ":" in origin_from:
        ctx.sender_id = origin_from.split(":", 1)[1]
    if isinstance(origin_to, str) and ":" in origin_to:
        ctx.chat_id = origin_to.split(":", 1)[1]
    return ctx


def _handle_record(
    handler: MessageHandler,
    record: dict,
    ctx: MessageContext,
    allow_bot_messages: bool,
) -> None:
    if record.get("type") != "message":
        return
    msg = record.get("message") or {}
    role = msg.get("role")
    if role != "user" and not (allow_bot_messages and role == "assistant"):
        return
    for item in msg.get("content", []):
        if item.get("type") != "text":
            continue
        text = item.get("text", "")
        if text:
            handler(text, record, ctx)
