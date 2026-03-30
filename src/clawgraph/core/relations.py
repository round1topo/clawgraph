from __future__ import annotations

from enum import StrEnum


class Relation(StrEnum):
    HAS_INGRESS = "HAS_INGRESS"
    HAS_NODE = "HAS_NODE"
    EXPOSES = "EXPOSES"
    RECEIVED_IN = "RECEIVED_IN"
    BOUND_TO_SESSION = "BOUND_TO_SESSION"
    HANDLED_BY = "HANDLED_BY"
    TRIGGERS = "TRIGGERS"
    INVOKES = "INVOKES"
    EXECUTED_ON = "EXECUTED_ON"
    REPORTS = "REPORTS"
