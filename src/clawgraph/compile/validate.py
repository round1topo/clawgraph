from __future__ import annotations

from clawgraph.plugins.base import AssemblyPlugin


class ValidationError(Exception):
    pass


def validate_plugin(plugin: AssemblyPlugin) -> None:
    required_methods = [
        "define_ingresses",
        "define_nodes",
        "define_capabilities",
        "define_agents",
        "session_policy",
        "normalize",
        "rules",
    ]
    for method in required_methods:
        if not hasattr(plugin, method):
            raise ValidationError(f"plugin missing method: {method}")
