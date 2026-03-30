from __future__ import annotations

from clawgraph.runtime.engine import ClawGraphRuntime


class RuntimeProjector:
    def __init__(self, runtime: ClawGraphRuntime) -> None:
        self.runtime = runtime

    def project(self, runtime_fact: dict) -> None:
        # Placeholder: convert OpenClaw runtime facts to graph updates.
        return None
