from __future__ import annotations

from dataclasses import dataclass
import subprocess
import json
from typing import Any
from uuid import uuid4

from clawgraph.sidecar.config import SidecarConfig
from clawgraph.sidecar.http import OpenClawHttpClient
from clawgraph.core.types import Action


@dataclass(slots=True)
class ApprovalRequest:
    request_id: str
    channel: str
    payload: dict[str, Any]
    session_id: str | None = None
    session_key: str | None = None
    event_id: str | None = None
    status: str = "pending"
    decision: str | None = None


class OpenClawSidecarAdapter:
    def __init__(
        self,
        config: SidecarConfig | None = None,
        capability_map: dict[str, str] | None = None,
    ) -> None:
        self.config = config
        self._client = OpenClawHttpClient(config.gateway_url, config.gateway_token) if config else None
        self._capability_map = capability_map or {}
        self._approvals: dict[str, ApprovalRequest] = {}

    def set_capability_map(self, mapping: dict[str, str]) -> None:
        self._capability_map = mapping

    def build_session_key(self, session_key: str | None) -> str | None:
        if not session_key:
            return None
        if not self.config:
            return session_key
        prefix = self.config.session_prefix.rstrip(":")
        return f"{prefix}:{session_key}"

    def invoke_action(self, action: Action, session_key: str | None) -> None:
        tool = self._capability_map.get(action.capability_id or "")
        if not tool:
            raise ValueError(f"capability tool not found for action: {action.capability_id}")
        if not self._client:
            return None
        agent_id = action.agent_id or (self.config.agent_id if self.config else None)
        message_channel = self.config.message_channel if self.config else None
        effective_session = self.build_session_key(session_key)
        response = self._client.tools_invoke(
            tool=tool,
            args=action.params,
            session_key=effective_session,
            agent_id=agent_id,
            message_channel=message_channel,
        )
        if tool == "message.send":
            if self.config and self.config.mirror_output and session_key:
                message = action.params.get("message")
                if isinstance(message, str) and message:
                    self._inject_transcript(session_key, message)
            if response.status and response.status >= 400:
                self._send_via_cli(action.params, session_key=effective_session)

    def send_approval_request(
        self,
        channel: str,
        payload: dict[str, Any],
        session_id: str | None,
        session_key: str | None,
        event_id: str | None,
    ) -> str:
        request_id = f"approval-{uuid4().hex[:8]}"
        request = ApprovalRequest(
            request_id=request_id,
            channel=channel,
            payload=payload,
            session_id=session_id,
            session_key=session_key,
            event_id=event_id,
        )
        self._approvals[request_id] = request

        if self._client and self.config and self.config.approval_target:
            message = (
                f"Approval required: {payload}. "
                f"Reply with 'approve {request_id}' or 'reject {request_id}'."
            )
            self.send_message(
                channel=channel,
                target=self.config.approval_target,
                message=message,
                session_key=session_key,
            )
        return request_id

    def receive_approval_reply(self, request_id: str, decision: str) -> None:
        request = self._approvals.get(request_id)
        if request is None:
            raise KeyError(f"unknown approval request: {request_id}")
        request.decision = decision
        request.status = "resolved"

    def get_decision(self, request_id: str) -> str | None:
        request = self._approvals.get(request_id)
        if request is None:
            return None
        return request.decision

    def parse_approval_reply(self, text: str) -> tuple[str, str] | None:
        raw = text.strip().lower()
        if raw.startswith("approve "):
            return raw.split(" ", 1)[1], "approved"
        if raw.startswith("reject "):
            return raw.split(" ", 1)[1], "rejected"
        return None

    def send_message(self, channel: str, target: str, message: str, session_key: str | None = None) -> None:
        if not self._client:
            return None
        agent_id = self.config.agent_id if self.config else None
        effective_session = self.build_session_key(session_key)
        response = self._client.tools_invoke(
            tool="message.send",
            args={
                "channel": channel,
                "target": target,
                "message": message,
            },
            session_key=effective_session,
            agent_id=agent_id,
            message_channel=channel,
        )
        if self.config and self.config.mirror_output and session_key:
            self._inject_transcript(session_key, message)
        if response.status and response.status >= 400:
            self._send_via_cli({"channel": channel, "target": target, "message": message}, session_key=effective_session)

    def _send_via_cli(self, params: dict[str, Any], session_key: str | None = None) -> None:
        channel = params.get("channel")
        target = params.get("target")
        message = params.get("message")
        if not channel or not target or not message:
            return
        subprocess.run(
            [
                "openclaw",
                "message",
                "send",
                "--channel",
                str(channel),
                "--target",
                str(target),
                "--message",
                str(message),
                "--json",
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        if session_key and self.config and getattr(self.config, "mirror_output", False):
            self._inject_transcript(session_key, message)

    def _inject_transcript(self, session_key: str, message: str) -> None:
        subprocess.run(
            [
                "openclaw",
                "gateway",
                "call",
                "chat.inject",
                "--params",
                json.dumps({"sessionKey": session_key, "message": message, "label": "clawgraph"}),
                "--json",
            ],
            check=False,
            capture_output=True,
            text=True,
        )
