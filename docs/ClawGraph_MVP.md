# ClawGraph MVP (Occupancy + Facility Ops) - Runtime Fact Graph + Mermaid

This document implements the approved MVP plan for ClawGraph (Occupancy + Facility Ops demo). It defines the minimal runtime fact graph spec, provides Mermaid diagrams (structure + flow), and lays out a concrete MVP build plan with acceptance criteria.

## Runtime Fact Graph Spec (V0.1)

### Minimal Object Set
- `Gateway`
- `Ingress`
- `Node`
- `Capability`
- `Session`
- `Event`
- `Action`
- `Agent`

### Minimal Relationship Set
- `HAS_INGRESS`: `Gateway` -> `Ingress`
- `HAS_NODE`: `Gateway` -> `Node`
- `EXPOSES`: `Node` -> `Capability`
- `RECEIVED_IN`: `Event` -> `Ingress`
- `BOUND_TO_SESSION`: `Event` -> `Session`
- `BOUND_TO_SESSION`: `Action` -> `Session`
- `HANDLED_BY`: `Session` -> `Agent`
- `TRIGGERS`: `Event` -> `Action`
- `INVOKES`: `Action` -> `Capability`
- `EXECUTED_ON`: `Action` -> `Node`
- `REPORTS`: `Node` -> `Event`
- `REPORTS`: `Ingress` -> `Event`

### Boundary Clarification
- The runtime fact graph is a projection of runtime objects and events only.
- It does not attempt to model business ontology or governance overlays in V0.1.

## Mermaid Diagram 1: Runtime Fact Graph Structure

```mermaid
flowchart LR
  Gateway["Gateway"]
  Ingress["Ingress"]
  Node["Node"]
  Capability["Capability"]
  Session["Session"]
  Event["Event"]
  Action["Action"]
  Agent["Agent"]

  Gateway -->|"HAS_INGRESS"| Ingress
  Gateway -->|"HAS_NODE"| Node
  Node -->|"EXPOSES"| Capability
  Event -->|"RECEIVED_IN"| Ingress
  Event -->|"BOUND_TO_SESSION"| Session
  Action -->|"BOUND_TO_SESSION"| Session
  Session -->|"HANDLED_BY"| Agent
  Event -->|"TRIGGERS"| Action
  Action -->|"INVOKES"| Capability
  Action -->|"EXECUTED_ON"| Node
  Node -->|"REPORTS"| Event
  Ingress -->|"REPORTS"| Event
```

## Mermaid Diagram 2: Occupancy Flow (Event -> Action Closed Loop)

```mermaid
flowchart LR
  subgraph "OpenClaw Gateway"
    Ingress["Ingress Observation"]
    Node["Node"]
    Capability["Capability"]
  end

  subgraph "ClawGraph Sidecar"
    Normalize["Normalize Observation"]
    Event["Event"]
    Session["Session"]
    Timeline["Timeline"]
    ApprovalGate{"Approval Gate"}
    AwaitApproval["Await Approval"]
    Rules["Rule Engine"]
    Action["Action"]
  end

  Ingress -->|"observation"| Normalize
  Normalize -->|"event"| Event
  Event -->|"bind"| Session
  Session -->|"append"| Timeline
  Timeline -->|"gate"| ApprovalGate
  ApprovalGate -->|"no"| Rules
  ApprovalGate -->|"yes"| AwaitApproval
  AwaitApproval -->|"approved"| Rules
  Rules -->|"trigger"| Action
  Action -->|"invoke"| Capability
  Capability -->|"execute"| Node
  Node -->|"result"| Event
```

## MVP Build Plan (Occupancy)

### Scope
- Scenario: `Occupancy` (baseline) + `Facility Ops` (multi-agent demo).
- Delivery includes runnable sidecar + demo plugin.

### Assembly/Profile Plugin Responsibilities
- Object assembly: required `Ingress`, `Capability`, and `Agent` participation.
- Session policy: how observations bind into sessions (e.g., `room-<id>`).
- Event contract: which observations normalize into `occupancy_detected`.
- Action rules: minimal rules to close the loop (e.g., `occupancy_detected -> recheck`).

### Minimal Runtime Loop
- Observation enters via `Ingress`.
- Normalize to `Event`.
- Bind `Event` to `Session` and append to `Timeline`.
- Pass through `Approval Gate` and pause in `Await Approval` if required.
- `Rule Engine` evaluates timeline and triggers `Action`.
- `Action` invokes `Capability` on a `Node`.
- Execution result is reported back as a new `Event`.

### Acceptance Criteria (5 Checks)
- At least one ingress is connectable.
- Runtime objects are projected into the fact graph.
- An Assembly/Profile plugin can load an Occupancy scenario.
- Event -> Action -> Result closed loop works end-to-end.
- A session timeline can be queried to show source, handler, trigger, and result.

### Milestones
1. Finalize runtime object/relationship list.
2. Draft Occupancy plugin contract (ingress + rules + session policy).
3. Validate flow against diagrammed closed loop.
4. Review acceptance criteria against final plan output.

## Facility Ops (Multi-Agent Demo)

This demo extends the MVP with:
- Multi-agent action dispatch (`facility-sensor`, `facility-ops`, `facility-approver`).
- Group session routing (`feishu` group sessions).
- HITL gate with approver allowlist.
- Multiple tools mapped to different “terminals” (mocked via `message.send`).

### Apply to OpenClaw (agents)

Generate runtime pack + OpenClaw patch, and optionally apply agent entries:

```bash
python -m clawgraph.cli apply --plugin facility_ops --output /Users/xiaoyatao/clawgraph/dist
python -m clawgraph.cli apply --plugin facility_ops --output /Users/xiaoyatao/clawgraph/dist --apply
```

Artifacts:
- `runtime_pack_facility_ops.json`
- `openclaw_patch_facility_ops.json5`
