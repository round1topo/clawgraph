from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class EdgeSpec:
    src: str
    dst: str
    predicate: str | None = None


@dataclass(slots=True, frozen=True)
class GraphSpec:
    nodes: list[str]
    edges: list[EdgeSpec]
    entry: str
