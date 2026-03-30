from __future__ import annotations

from collections import defaultdict

from clawgraph.orchestration.types import Node, Edge, ExecutableGraph, NodeFunc, Predicate
from clawgraph.orchestration.spec import GraphSpec, EdgeSpec


class OrchestrationBuilder:
    def __init__(self) -> None:
        self._nodes: dict[str, Node] = {}
        self._edges: list[Edge] = []
        self._entry: str | None = None

    def add_node(self, name: str, fn: NodeFunc) -> "OrchestrationBuilder":
        if name in self._nodes:
            raise ValueError(f"node already exists: {name}")
        self._nodes[name] = Node(name=name, fn=fn)
        return self

    def add_edge(self, src: str, dst: str, predicate: Predicate | None = None) -> "OrchestrationBuilder":
        self._edges.append(Edge(src=src, dst=dst, predicate=predicate))
        return self

    def set_entry(self, name: str) -> "OrchestrationBuilder":
        self._entry = name
        return self

    def compile(self) -> ExecutableGraph:
        if self._entry is None:
            raise ValueError("entry node is required")
        if self._entry not in self._nodes:
            raise ValueError(f"entry node not found: {self._entry}")
        self._validate_edges()
        return ExecutableGraph(nodes=self._nodes, edges=self._edges, entry=self._entry)

    def to_spec(self) -> GraphSpec:
        if self._entry is None:
            raise ValueError("entry node is required")
        return GraphSpec(
            nodes=list(self._nodes.keys()),
            edges=[
                EdgeSpec(
                    src=edge.src,
                    dst=edge.dst,
                    predicate=edge.predicate.__name__ if edge.predicate else None,
                )
                for edge in self._edges
            ],
            entry=self._entry,
        )

    def _validate_edges(self) -> None:
        for edge in self._edges:
            if edge.src not in self._nodes:
                raise ValueError(f"edge src missing: {edge.src}")
            if edge.dst not in self._nodes:
                raise ValueError(f"edge dst missing: {edge.dst}")

        adjacency = defaultdict(list)
        for edge in self._edges:
            adjacency[edge.src].append(edge.dst)
        if self._entry not in adjacency and len(self._nodes) > 1:
            raise ValueError("entry node has no outgoing edges")
