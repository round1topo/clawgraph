from __future__ import annotations

from dataclasses import dataclass

from clawgraph.orchestration.types import ExecutableGraph, State, Edge


@dataclass(slots=True)
class RunResult:
    state: State
    trace: list[str]


class GraphRunner:
    def run(self, graph: ExecutableGraph, state: State, max_steps: int = 100) -> RunResult:
        return self.run_from(graph, state, graph.entry, max_steps=max_steps)

    def run_from(self, graph: ExecutableGraph, state: State, start_node: str, max_steps: int = 100) -> RunResult:
        trace: list[str] = []
        current = start_node
        steps = 0

        while current is not None:
            if steps >= max_steps:
                raise RuntimeError("max_steps exceeded")
            node = graph.nodes[current]
            trace.append(current)
            state = node.fn(state)
            if state.get("_halt") is True:
                break
            current = self._next_node(graph, current, state)
            steps += 1

        return RunResult(state=state, trace=trace)

    def _next_node(self, graph: ExecutableGraph, current: str, state: State) -> str | None:
        outgoing = [edge for edge in graph.edges if edge.src == current]
        if not outgoing:
            return None
        for edge in outgoing:
            if edge.predicate is None or edge.predicate(state):
                return edge.dst
        return None
