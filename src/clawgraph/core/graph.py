from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable

from .relations import Relation


@dataclass(slots=True)
class Edge:
    src: str
    rel: Relation
    dst: str
    metadata: dict[str, Any] = field(default_factory=dict)


class RuntimeFactGraph:
    def __init__(self) -> None:
        self._nodes: dict[str, Any] = {}
        self._edges: list[Edge] = []

    def add_node(self, node: Any) -> None:
        self._nodes[node.id] = node

    def get_node(self, node_id: str) -> Any | None:
        return self._nodes.get(node_id)

    def nodes(self) -> Iterable[Any]:
        return self._nodes.values()

    def add_edge(self, src: str, rel: Relation, dst: str, metadata: dict[str, Any] | None = None) -> None:
        self._edges.append(Edge(src=src, rel=rel, dst=dst, metadata=metadata or {}))

    def edges(self, rel: Relation | None = None) -> list[Edge]:
        if rel is None:
            return list(self._edges)
        return [edge for edge in self._edges if edge.rel == rel]

    def find_edges_from(self, src: str) -> list[Edge]:
        return [edge for edge in self._edges if edge.src == src]

    def find_edges_to(self, dst: str) -> list[Edge]:
        return [edge for edge in self._edges if edge.dst == dst]
