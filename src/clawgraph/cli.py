from __future__ import annotations

import argparse
import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from clawgraph.compile.runtime_pack import RuntimePackCompiler
from clawgraph.plugins.occupancy import OccupancyPlugin
from clawgraph.plugins.facility_ops import FacilityOpsPlugin
from clawgraph.runtime.orchestrated_engine import OrchestratedClawGraphRuntime
from clawgraph.runtime.state import RuntimeState


@dataclass(slots=True)
class ApplyResult:
    runtime_pack_path: Path
    patch_path: Path
    agents_added: list[str]


def _parse_json_from_output(raw: str) -> Any:
    decoder = json.JSONDecoder()
    for idx, ch in enumerate(raw):
        if ch not in "[{":
            continue
        try:
            obj, _ = decoder.raw_decode(raw[idx:])
            return obj
        except json.JSONDecodeError:
            continue
    raise ValueError("failed to parse json from output")


def _run_openclaw_config_get(path: str) -> Any:
    proc = subprocess.run(
        ["openclaw", "config", "get", path, "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    raw = (proc.stdout or "") + (proc.stderr or "")
    return _parse_json_from_output(raw)


def _run_openclaw_config_set(path: str, value: Any) -> None:
    payload = json.dumps(value, ensure_ascii=True)
    subprocess.run(
        ["openclaw", "config", "set", path, payload, "--strict-json"],
        check=True,
    )


def _build_plugin(name: str, approvers: list[str] | None = None):
    if name == "occupancy":
        return OccupancyPlugin()
    if name == "facility_ops":
        return FacilityOpsPlugin(approvers=approvers or [])
    raise ValueError(f"unknown plugin: {name}")


def _collect_openclaw_agents(plugin) -> list[str]:
    bindings = plugin.agent_bindings()
    agents: list[str] = []
    for binding in bindings:
        agent_id = binding.get("openclaw_agent") or binding.get("id")
        if agent_id:
            agents.append(agent_id)
    return agents


def _merge_agents(existing: list[dict[str, Any]], desired_ids: list[str]) -> tuple[list[dict[str, Any]], list[str]]:
    seen = {item.get("id") for item in existing if isinstance(item, dict)}
    added: list[str] = []
    merged = list(existing)
    for agent_id in desired_ids:
        if agent_id in seen:
            continue
        merged.append(
            {
                "id": agent_id,
                "name": agent_id,
                "workspace": f"~/.openclaw/workspace-{agent_id}",
            }
        )
        added.append(agent_id)
    return merged, added


def apply(plugin_name: str, output_dir: Path, apply_changes: bool, approvers: list[str] | None = None) -> ApplyResult:
    output_dir.mkdir(parents=True, exist_ok=True)

    plugin = _build_plugin(plugin_name, approvers=approvers)
    runtime = OrchestratedClawGraphRuntime(state=RuntimeState(), plugin=plugin)
    pack = runtime.compile_pack()
    runtime_pack_path = output_dir / f"runtime_pack_{plugin_name}.json"
    runtime_pack_path.write_text(pack.to_json(indent=2), encoding="utf-8")

    desired_agents = _collect_openclaw_agents(plugin)
    existing_agents = _run_openclaw_config_get("agents.list")
    if not isinstance(existing_agents, list):
        existing_agents = []
    merged_agents, added = _merge_agents(existing_agents, desired_agents)

    patch = {"agents": {"list": merged_agents}}
    patch_path = output_dir / f"openclaw_patch_{plugin_name}.json5"
    patch_path.write_text(json.dumps(patch, indent=2, ensure_ascii=True), encoding="utf-8")

    if apply_changes and added:
        _run_openclaw_config_set("agents.list", merged_agents)

    return ApplyResult(runtime_pack_path=runtime_pack_path, patch_path=patch_path, agents_added=added)


def main() -> None:
    parser = argparse.ArgumentParser(prog="clawgraph")
    sub = parser.add_subparsers(dest="command", required=True)

    apply_parser = sub.add_parser("apply", help="Compile runtime pack and update OpenClaw agents.")
    apply_parser.add_argument("--plugin", default="facility_ops", choices=["facility_ops", "occupancy"])
    apply_parser.add_argument("--output", default=str(Path.cwd() / "dist"))
    apply_parser.add_argument("--apply", action="store_true", help="Apply changes to OpenClaw config.")
    apply_parser.add_argument("--approver", action="append", default=[], help="Approver open_id list (repeatable)")

    args = parser.parse_args()

    if args.command == "apply":
        result = apply(
            plugin_name=args.plugin,
            output_dir=Path(args.output),
            apply_changes=args.apply,
            approvers=args.approver,
        )
        print(f"runtime_pack={result.runtime_pack_path}")
        print(f"openclaw_patch={result.patch_path}")
        if result.agents_added:
            print(f"agents_added={','.join(result.agents_added)}")
        else:
            print("agents_added=none")


if __name__ == "__main__":
    main()
