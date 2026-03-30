from __future__ import annotations

from typing import Protocol

from clawgraph.core.types import Action
from clawgraph.runtime.types import Observation
from clawgraph.compile.runtime_pack import RuntimePack


class RuntimeProtocol(Protocol):
    def ingest_observation(self, observation: Observation) -> list[Action]: ...

    def resume_approval(self, request_id: str, decision: str) -> list[Action]: ...

    def compile_pack(self) -> RuntimePack: ...
