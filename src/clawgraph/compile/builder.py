from __future__ import annotations

from clawgraph.core.graph import RuntimeFactGraph
from clawgraph.core.relations import Relation
from clawgraph.core.types import Gateway, Ingress, Node, Capability, Agent
from clawgraph.runtime.interfaces import RuntimeProtocol
from clawgraph.runtime.orchestrated_engine import OrchestratedClawGraphRuntime
from clawgraph.runtime.state import RuntimeState
from clawgraph.compile.validate import validate_plugin
from clawgraph.plugins.base import AssemblyPlugin


class ClawGraphBuilder:
    def __init__(self) -> None:
        self._gateway_id: str | None = None
        self._plugin: AssemblyPlugin | None = None

    def with_gateway(self, gateway_id: str) -> "ClawGraphBuilder":
        self._gateway_id = gateway_id
        return self

    def with_plugin(self, plugin: AssemblyPlugin) -> "ClawGraphBuilder":
        self._plugin = plugin
        return self

    def compile(self) -> RuntimeProtocol:
        if self._gateway_id is None:
            raise ValueError("gateway_id is required")
        if self._plugin is None:
            raise ValueError("plugin is required")
        validate_plugin(self._plugin)
        state = RuntimeState()
        graph = state.graph

        gateway = Gateway(id=self._gateway_id, name="OpenClaw Gateway")
        graph.add_node(gateway)

        ingresses = list(self._plugin.define_ingresses())
        nodes = list(self._plugin.define_nodes())
        capabilities = list(self._plugin.define_capabilities())
        agents = list(self._plugin.define_agents())

        for ingress in ingresses:
            graph.add_node(ingress)
            graph.add_edge(gateway.id, Relation.HAS_INGRESS, ingress.id)

        for node in nodes:
            graph.add_node(node)
            graph.add_edge(gateway.id, Relation.HAS_NODE, node.id)

        for capability in capabilities:
            graph.add_node(capability)

        for agent in agents:
            graph.add_node(agent)

        for node in nodes:
            for capability_id in self._plugin.node_capabilities(node.id):
                graph.add_edge(node.id, Relation.EXPOSES, capability_id)

        return OrchestratedClawGraphRuntime(state=state, plugin=self._plugin)
