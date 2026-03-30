from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from clawgraph.orchestration.spec import GraphSpec, EdgeSpec
from clawgraph.plugins.base import AssemblyPlugin


@dataclass(slots=True)
class RuntimePack:
    version: str
    scenario: str
    created_at: str
    graph: GraphSpec
    approval_channel: str | None = None
    ingresses: list[dict[str, Any]] = field(default_factory=list)
    capabilities: list[dict[str, Any]] = field(default_factory=list)
    agents: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "scenario": self.scenario,
            "created_at": self.created_at,
            "graph": {
                "nodes": self.graph.nodes,
                "edges": [
                    {
                        "src": edge.src,
                        "dst": edge.dst,
                        "predicate": edge.predicate,
                    }
                    for edge in self.graph.edges
                ],
                "entry": self.graph.entry,
            },
            "approval_channel": self.approval_channel,
            "ingresses": self.ingresses,
            "capabilities": self.capabilities,
            "agents": self.agents,
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=True)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "RuntimePack":
        graph_payload = payload["graph"]
        edges = [EdgeSpec(**edge) for edge in graph_payload.get("edges", [])]
        graph = GraphSpec(nodes=graph_payload["nodes"], edges=edges, entry=graph_payload["entry"])
        return cls(
            version=payload["version"],
            scenario=payload["scenario"],
            created_at=payload["created_at"],
            graph=graph,
            approval_channel=payload.get("approval_channel"),
            ingresses=payload.get("ingresses", []),
            capabilities=payload.get("capabilities", []),
            agents=payload.get("agents", []),
        )

    @classmethod
    def from_json(cls, raw: str) -> "RuntimePack":
        return cls.from_dict(json.loads(raw))


class RuntimePackCompiler:
    def __init__(self, version: str = "0.1") -> None:
        self.version = version

    def compile(self, plugin: AssemblyPlugin, graph_spec: GraphSpec) -> RuntimePack:
        created_at = datetime.now(timezone.utc).isoformat()
        return RuntimePack(
            version=self.version,
            scenario=plugin.scenario_name(),
            created_at=created_at,
            graph=graph_spec,
            approval_channel=plugin.approval_channel(),
            ingresses=plugin.ingress_bindings(),
            capabilities=plugin.capability_bindings(),
            agents=plugin.agent_bindings(),
        )
