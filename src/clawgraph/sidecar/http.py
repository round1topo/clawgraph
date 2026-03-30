from __future__ import annotations

import json
import urllib.request
import urllib.error
from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class HttpResponse:
    status: int
    body: dict[str, Any]


class OpenClawHttpClient:
    def __init__(self, base_url: str, token: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token

    def tools_invoke(
        self,
        tool: str,
        args: dict[str, Any],
        session_key: str | None = None,
        agent_id: str | None = None,
        message_channel: str | None = None,
    ) -> HttpResponse:
        url = f"{self.base_url}/tools/invoke"
        payload: dict[str, Any] = {"tool": tool, "args": args}
        if session_key:
            payload["sessionKey"] = session_key

        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, method="POST")
        req.add_header("Content-Type", "application/json")
        req.add_header("Authorization", f"Bearer {self.token}")
        if agent_id:
            req.add_header("x-openclaw-agent-id", agent_id)
        if message_channel:
            req.add_header("x-openclaw-message-channel", message_channel)

        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                return HttpResponse(status=resp.status, body=body)
        except urllib.error.HTTPError as err:
            try:
                payload = err.read().decode("utf-8")
                body = json.loads(payload) if payload else {"error": "http_error"}
            except Exception:
                body = {"error": "http_error", "status": err.code}
            return HttpResponse(status=err.code, body=body)
        except Exception as err:
            return HttpResponse(status=0, body={"error": "request_failed", "detail": str(err)})
