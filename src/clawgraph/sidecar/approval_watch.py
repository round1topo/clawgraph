from __future__ import annotations

from clawgraph.runtime.orchestrated_engine import OrchestratedClawGraphRuntime
from clawgraph.sidecar.log_watch import watch_messages, MessageContext


def watch_approvals(runtime: OrchestratedClawGraphRuntime, agent_id: str, poll_interval: float = 1.0) -> None:
    def _handle(text: str, _record: dict, ctx: MessageContext) -> None:
        parsed = runtime.adapter.parse_approval_reply(text)
        if not parsed:
            return
        request_id, decision = parsed
        if not runtime.plugin.can_approve(ctx.sender_id):
            return
        try:
            runtime.resume_approval(request_id, decision)
        except KeyError:
            return

    watch_messages(agent_id, _handle, poll_interval=poll_interval)
