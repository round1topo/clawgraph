# OpenClaw Sidecar (Writeback)

This document shows how the ClawGraph sidecar writes actions back to OpenClaw Gateway.

## Isolation Guidance
- Use a dedicated agent id (e.g. `clawgraph`).
- Use a dedicated session key prefix (e.g. `clawgraph`).
- Use a dedicated approval channel/target to avoid polluting main chat flows.

## Required Gateway Settings
- Gateway auth mode: `token`
- Ensure the Gateway is reachable from the sidecar
- If running in Docker, set `gateway.bind = 0.0.0.0` and publish the port

## Sidecar Environment Variables
- `OPENCLAW_GATEWAY_URL` (default `http://127.0.0.1:18789`)
- `OPENCLAW_GATEWAY_TOKEN` (required)
- `OPENCLAW_AGENT_ID` (default `clawgraph`)
- `OPENCLAW_SESSION_PREFIX` (default `clawgraph`)
- `OPENCLAW_MESSAGE_CHANNEL` (default `feishu`)
- `OPENCLAW_APPROVAL_TARGET` (required to send approval messages)
- `OPENCLAW_GROUP_CHAT_ID` (optional, defaults to approval target)
- `OPENCLAW_APPROVERS` (optional, comma-separated sender ids allowed to approve)
- `OPENCLAW_ENTRY_MODE` (`gateway` or `log`, default `gateway`)
- `OPENCLAW_ALLOW_BOT_MESSAGES` (`0|1`, default `0`) — allow bot-authored messages to trigger `/clawgraph` (test mode)
- `OPENCLAW_MIRROR_OUTPUT` (`0|1`, default `1`) — mirror sidecar outputs into transcript via `chat.inject`
- `OPENCLAW_ENV_FILE` (optional, load env vars from a file)

## Writeback Mechanism
The sidecar uses the Gateway HTTP endpoint:

`POST /tools/invoke`

Headers:
- `Authorization: Bearer <token>`
- `x-openclaw-agent-id: <agentId>`
- `x-openclaw-message-channel: <channel>`

Body:
```json
{
  "tool": "<tool-name>",
  "args": { "k": "v" },
  "sessionKey": "<prefix:session>"
}
```

## Approval (HITL)
When an approval is required, the sidecar sends:
- Tool: `message.send`
- Args: `{ "channel": "<channel>", "target": "<target>", "message": "..." }`

Replies should be normalized to:
- `approve <request_id>`
- `reject <request_id>`

## Feishu Command Trigger (Group)
Send a command in the Feishu group to trigger the flow:

```
/clawgraph occupancy room=301 occupied=true
```

Facility Ops (multi-agent demo):
```
/clawgraph incident room=301 severity=high
/clawgraph clear room=301
/clawgraph status room=301
```

Notes:
- Prefix is strict: `/clawgraph`
- `occupied` accepts `true|false|1|0|yes|no`

## Gateway-based Entry (Recommended)
The sidecar now uses `openclaw gateway call` to read `sessions.list` + `chat.history`,
so it no longer tails session logs by default.

It extracts:
- `sessionKey` (group session key)
- `senderLabel` (includes `open_id` for approval checks)
- `chat_id` from session origin metadata

## Log-based Entry (Fallback)
Set `OPENCLAW_ENTRY_MODE=log` to tail OpenClaw session logs instead.

Gateway example:
```bash
OPENCLAW_ENV_FILE=/Users/xiaoyatao/clawgraph/.env.sidecar \
python /Users/xiaoyatao/clawgraph/examples/sidecar_run.py
```

Facility Ops example:
```bash
OPENCLAW_ENV_FILE=/Users/xiaoyatao/clawgraph/.env.sidecar \
python /Users/xiaoyatao/clawgraph/examples/sidecar_facility_ops.py
```

It watches:
`~/.openclaw/agents/<agentId>/sessions/*.jsonl`

Session metadata is resolved via:
`~/.openclaw/agents/<agentId>/sessions/sessions.json`

## Where this lives in code
- Adapter: `/Users/xiaoyatao/clawgraph/src/clawgraph/adapters/openclaw.py`
- HTTP client: `/Users/xiaoyatao/clawgraph/src/clawgraph/sidecar/http.py`
- Config: `/Users/xiaoyatao/clawgraph/src/clawgraph/sidecar/config.py`
