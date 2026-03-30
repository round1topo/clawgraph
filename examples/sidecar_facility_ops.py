from clawgraph.plugins.facility_ops import FacilityOpsPlugin
from clawgraph.runtime.orchestrated_engine import OrchestratedClawGraphRuntime
from clawgraph.runtime.state import RuntimeState
from clawgraph.runtime.types import Observation
from clawgraph.adapters.openclaw import OpenClawSidecarAdapter
from clawgraph.sidecar.config import SidecarConfig
from clawgraph.sidecar.log_watch import watch_messages, MessageContext
from clawgraph.sidecar.gateway_watch import watch_gateway_messages
from clawgraph.sidecar.command_parser import parse_command


def main() -> None:
    config = SidecarConfig.from_env()
    adapter = OpenClawSidecarAdapter(config=config)
    plugin = FacilityOpsPlugin(approvers=config.approvers)
    runtime = OrchestratedClawGraphRuntime(state=RuntimeState(), plugin=plugin, adapter=adapter)

    def handle_text(text: str, _record: dict, ctx: MessageContext) -> None:
        parsed = runtime.adapter.parse_approval_reply(text)
        if parsed:
            request_id, decision = parsed
            if runtime.plugin.can_approve(ctx.sender_id):
                try:
                    runtime.resume_approval(request_id, decision)
                except KeyError:
                    pass
            return

        cmd = parse_command(text, prefix="/clawgraph")
        if not cmd:
            return
        if cmd.name not in {"incident", "clear", "status"}:
            return
        room = cmd.args.get("room", "unknown")
        severity = cmd.args.get("severity", "low").lower()
        observation = Observation(
            source=ctx.channel or "feishu",
            payload={
                "command": cmd.name,
                "room": room,
                "severity": severity,
                "sender_id": ctx.sender_id,
                "chat_id": ctx.chat_id or config.group_chat_id,
                "session_key": ctx.session_key,
                "channel": ctx.channel or config.message_channel,
                "approval_target": config.approval_target,
            },
        )
        actions = runtime.ingest_observation(observation)
        if config.approval_target:
            adapter.send_message(
                channel=config.message_channel,
                target=config.approval_target,
                message=f"clawgraph: facility command={cmd.name} room={room} severity={severity} actions={len(actions)}",
                session_key=ctx.session_key,
            )

    if config.entry_mode == "gateway":
        watch_gateway_messages(
            agent_id=config.agent_id,
            channel=config.message_channel,
            group_chat_id=config.group_chat_id,
            handler=handle_text,
            allow_bot_messages=config.allow_bot_messages,
        )
    else:
        watch_messages(
            config.agent_id,
            handle_text,
            allow_bot_messages=config.allow_bot_messages,
        )


if __name__ == "__main__":
    main()
