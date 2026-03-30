from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path


def _load_env_file(path: str) -> dict[str, str]:
    env: dict[str, str] = {}
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        env[key.strip()] = value.strip().strip("\"'")
    return env


@dataclass(slots=True)
class SidecarConfig:
    gateway_url: str
    gateway_token: str
    agent_id: str
    session_prefix: str
    message_channel: str
    approval_target: str | None
    group_chat_id: str | None
    approvers: list[str]
    entry_mode: str
    allow_bot_messages: bool
    mirror_output: bool

    @classmethod
    def from_env(cls) -> "SidecarConfig":
        env_file = os.environ.get("OPENCLAW_ENV_FILE")
        file_env = _load_env_file(env_file) if env_file else {}
        get = lambda k, d=None: os.environ.get(k) or file_env.get(k, d)

        gateway_url = get("OPENCLAW_GATEWAY_URL", "http://127.0.0.1:18789")
        gateway_token = get("OPENCLAW_GATEWAY_TOKEN", "")
        agent_id = get("OPENCLAW_AGENT_ID", "clawgraph")
        session_prefix = get("OPENCLAW_SESSION_PREFIX", "clawgraph")
        message_channel = get("OPENCLAW_MESSAGE_CHANNEL", "feishu")
        approval_target = get("OPENCLAW_APPROVAL_TARGET")
        group_chat_id = get("OPENCLAW_GROUP_CHAT_ID") or approval_target
        raw_approvers = get("OPENCLAW_APPROVERS", "")
        approvers = [item.strip() for item in raw_approvers.split(",") if item.strip()]
        entry_mode = get("OPENCLAW_ENTRY_MODE", "gateway").lower()
        allow_bot_messages = str(get("OPENCLAW_ALLOW_BOT_MESSAGES", "0")).lower() in {"1", "true", "yes", "y", "on"}
        mirror_output = str(get("OPENCLAW_MIRROR_OUTPUT", "1")).lower() in {"1", "true", "yes", "y", "on"}
        if not gateway_token:
            raise ValueError("OPENCLAW_GATEWAY_TOKEN is required")
        return cls(
            gateway_url=gateway_url,
            gateway_token=gateway_token,
            agent_id=agent_id,
            session_prefix=session_prefix,
            message_channel=message_channel,
            approval_target=approval_target,
            group_chat_id=group_chat_id,
            approvers=approvers,
            entry_mode=entry_mode,
            allow_bot_messages=allow_bot_messages,
            mirror_output=mirror_output,
        )
