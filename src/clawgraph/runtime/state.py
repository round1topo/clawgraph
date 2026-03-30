from __future__ import annotations

from dataclasses import dataclass, field

from clawgraph.core.graph import RuntimeFactGraph
from clawgraph.core.timeline import SessionTimeline


@dataclass(slots=True)
class RuntimeState:
    graph: RuntimeFactGraph = field(default_factory=RuntimeFactGraph)
    timeline: SessionTimeline = field(default_factory=SessionTimeline)
