from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable


State = dict[str, Any]
NodeFunc = Callable[[State], State]
Predicate = Callable[[State], bool]


@dataclass(slots=True, frozen=True)
class Node:
    name: str
    fn: NodeFunc


@dataclass(slots=True, frozen=True)
class Edge:
    src: str
    dst: str
    predicate: Predicate | None = None


@dataclass(slots=True, frozen=True)
class ExecutableGraph:
    nodes: dict[str, Node]
    edges: list[Edge]
    entry: str
