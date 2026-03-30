# Case Session Runtime Design

## Purpose
This document defines the case session runtime contract. It fixes the primary object, the primary chain, and the runtime boundaries to prevent drift.

One-line definition:
clawgraph 是 case session runtime，不是 graph 包装的规则引擎。

## Primary Object (First-Class Citizen)
The first-class citizen is `CaseSession`.
Plugins, chat sessions, and graphs are implementation details. They are not the primary object.

## Session Types
Chat Entry Session:
- Represents an inbound channel conversation (e.g., a group chat).
- Purpose: ingress and routing context.
- Lifespan: tied to the messaging channel and user traffic.
- Data: raw messages and channel metadata.

Case Session:
- Represents a single business case (incident, request, exception, task).
- Purpose: the authoritative unit of work, approvals, actions, and outcomes.
- Lifespan: from first event until closed/archived.
- Data: event timeline, action plan, approvals, receipts, and summary.

Relationship:
- Multiple chat entry sessions can map to one case session.
- A case session may be initiated without chat (system event, device signal, webhook).

## Primary Chain (Runtime Contract)
The only valid business chain is:

Observation -> Event -> CaseSession -> ActionPlan -> ApprovalDecision -> ActionReceipt -> CaseSummary

Definitions:
- Observation: raw input from a source (human, system, device).
- Event: normalized runtime fact derived from observation.
- CaseSession: the owning runtime container for the case.
- ActionPlan: the planned actions and dependencies before execution.
- ApprovalDecision: explicit approval/denial for the action plan or a gated subset.
- ActionReceipt: execution result of actions, including status and outputs.
- CaseSummary: final, immutable summary of the case.

Constraints:
- Actions cannot be emitted without an ActionPlan.
- ActionPlan cannot be executed without ApprovalDecision when a gate exists.
- ActionReceipt must be linked back to CaseSession timeline and graph projection.
- CaseSummary closes the case session and is the final archive target.

## Timeline Semantics
Timeline is the canonical runtime record for a case session.

Entry types:
- event: a normalized fact (who/what/when) derived from observation.
- action: a planned or emitted action (intent + target + capability).
- approval: a decision point (approved/denied/expired) on a plan or subset.
- result: the execution outcome (receipt, error, or output artifact).

Rules:
- Each action must have a preceding event or plan entry.
- Each result must reference the action it fulfills.
- Approval entries must specify the scope (plan or action subset).

## Projector Responsibilities (Boundary)
The projector’s role is to project runtime facts into the graph and timeline.

Allowed:
- Create/update nodes and edges that represent runtime facts.
- Bind events/actions/results to the owning case session.
- Append timeline entries and maintain causal links.

Not allowed:
- Do not add business ontology beyond runtime facts.
- Do not infer or invent new business semantics.
- Do not perform orchestration or execution logic.

## Operational Answers (Acceptance Check)
Where does an incident archive?
- It is archived in the CaseSummary of its CaseSession and referenced by the case session ID.

What is approval approving?
- ApprovalDecision approves the ActionPlan (or a gated subset) for the CaseSession.

Where does execution result write back?
- ActionReceipt is written to the CaseSession timeline and projected into the runtime fact graph.

## Implementation Checklist (Contract Verification)
Use this checklist to validate the runtime implementation against the contract.

- CaseSession is the primary runtime object used for ownership and persistence.
- Chat entry sessions are only ingress/context and never used as the case owner.
- Observations are normalized into Events before entering the case timeline.
- ActionPlan is produced before any Action is emitted.
- ApprovalDecision gates execution when required.
- ActionReceipt always writes back to the case timeline and graph projection.
- CaseSummary is the only archive target for a case and is immutable after close.
- Projector only projects runtime facts and does not perform orchestration.
