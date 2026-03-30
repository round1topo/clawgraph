from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class Command:
    name: str
    args: dict[str, str]


def _normalize_candidate(line: str, prefix: str) -> str | None:
    candidate = line.strip()
    if not candidate:
        return None

    if not candidate.startswith(prefix) and ": " in candidate:
        after = candidate.split(": ", 1)[1].strip()
        if after.startswith(prefix):
            candidate = after

    if not candidate.startswith(prefix):
        return None

    if candidate.startswith(f"{prefix}@"):
        rest = candidate[len(prefix) + 1 :]
        if ":" in rest:
            _, tail = rest.split(":", 1)
            candidate = f"{prefix} {tail.lstrip()}"
        elif " " in rest:
            _, tail = rest.split(" ", 1)
            candidate = f"{prefix} {tail.lstrip()}"
        else:
            candidate = prefix

    if candidate.startswith(f"{prefix}:"):
        candidate = f"{prefix} {candidate[len(prefix) + 1 :].lstrip()}"

    return candidate


def parse_command(text: str, prefix: str = "/clawgraph") -> Command | None:
    for raw in text.splitlines():
        normalized = _normalize_candidate(raw, prefix)
        if not normalized:
            continue
        parts = normalized.split()
        if len(parts) < 2:
            return None
        name = parts[1].lower()
        args: dict[str, str] = {}
        for token in parts[2:]:
            if "=" not in token:
                continue
            key, value = token.split("=", 1)
            args[key.strip().lower()] = value.strip()
        return Command(name=name, args=args)
    return None
