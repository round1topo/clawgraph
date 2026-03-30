from __future__ import annotations

import json
import re
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Any

from clawgraph.sidecar.log_watch import MessageContext

MessageHandler = Callable[[str, dict, MessageContext], None]

SENDER_LABEL_RE = re.compile(r"\(([^)]+)\)")


def _parse_json_from_output(raw: str) -> Any:
    decoder = json.JSONDecoder()
    for idx, ch in enumerate(raw):
        if ch not in "[{":
            continue
        try:
            obj, _ = decoder.raw_decode(raw[idx:])
            return obj
        except json.JSONDecodeError:
            continue
    raise ValueError("failed to parse json from output")


def _gateway_call(method: str, params: dict[str, Any]) -> Any:
    proc = subprocess.run(
        ["openclaw", "gateway", "call", method, "--params", json.dumps(params), "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    raw = (proc.stdout or "") + (proc.stderr or "")
    return _parse_json_from_output(raw)


def _extract_text(content: list[dict]) -> str:
    parts: list[str] = []
    for item in content:
        if item.get("type") == "text":
            text = item.get("text", "")
            if text:
                parts.append(text)
    return "\n".join(parts)


def _extract_sender_id(sender_label: str | None) -> str | None:
    if not sender_label:
        return None
    match = SENDER_LABEL_RE.search(sender_label)
    if match:
        return match.group(1)
    return None


def _load_state(path: Path) -> dict[str, int]:
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    if not isinstance(payload, dict):
        return {}
    out: dict[str, int] = {}
    for key, value in payload.items():
        if isinstance(key, str) and isinstance(value, int):
            out[key] = value
    return out


def _save_state(path: Path, state: dict[str, int]) -> None:
    path.write_text(json.dumps(state, indent=2, ensure_ascii=True), encoding="utf-8")


def watch_gateway_messages(
    agent_id: str,
    channel: str,
    group_chat_id: str | None,
    handler: MessageHandler,
    poll_interval: float = 2.0,
    state_path: Path | None = None,
    allow_bot_messages: bool = False,
) -> None:
    state_path = state_path or Path("/Users/xiaoyatao/clawgraph/.sidecar_state.json")
    last_seen = _load_state(state_path)

    while True:
        sessions = _gateway_call(
            "sessions.list",
            {
                "limit": 200,
                "includeLastMessage": False,
                "agentId": agent_id,
            },
        )
        rows = sessions.get("sessions", []) if isinstance(sessions, dict) else []
        for row in rows:
            if not isinstance(row, dict):
                continue
            if row.get("channel") != channel:
                continue
            if row.get("chatType") != "group":
                continue
            session_key = row.get("key")
            origin = row.get("origin") or {}
            origin_to = origin.get("to") if isinstance(origin, dict) else None
            chat_id = None
            if isinstance(origin_to, str) and ":" in origin_to:
                chat_id = origin_to.split(":", 1)[1]
            if group_chat_id and chat_id and chat_id != group_chat_id:
                continue
            if not session_key:
                continue

            history = _gateway_call(
                "chat.history",
                {"sessionKey": session_key, "limit": 50},
            )
            messages = history.get("messages", []) if isinstance(history, dict) else []
            last_ts = last_seen.get(session_key, 0)
            for msg in messages:
                if not isinstance(msg, dict):
                    continue
                role = msg.get("role")
                if role != "user" and not (allow_bot_messages and role == "assistant"):
                    continue
                ts = msg.get("timestamp") or 0
                if not isinstance(ts, int):
                    continue
                if ts <= last_ts:
                    continue
                text = _extract_text(msg.get("content", []))
                if not text:
                    continue
                sender_label = msg.get("senderLabel")
                sender_id = _extract_sender_id(sender_label)
                ctx = MessageContext(
                    session_id=history.get("sessionId"),
                    session_key=session_key,
                    channel=channel,
                    chat_id=chat_id,
                    sender_id=sender_id,
                    chat_type=row.get("chatType"),
                    account_id=row.get("lastAccountId") or row.get("deliveryContext", {}).get("accountId"),
                )
                handler(text, msg, ctx)
                last_ts = max(last_ts, ts)
            if last_ts:
                last_seen[session_key] = last_ts
        _save_state(state_path, last_seen)
        time.sleep(poll_interval)
