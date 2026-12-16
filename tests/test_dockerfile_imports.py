"""Offline AST test: every Dockerfile copies all transitive first-party imports of its entrypoint."""

from __future__ import annotations

import ast
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
FIRST_PARTY_ROOTS = {
    "agent",
    "apps",
    "baseline",
    "broker",
    "evals",
    "lab",
    "observability",
    "shared",
    "tools",
    "verifier",
}


def _parse_dockerfile(df_path: Path) -> tuple[set[Path], list[str]]:
    """Return (copied_repo_paths, entrypoint_modules) for a Dockerfile."""
    copied: set[Path] = set()
    entry_mods: list[str] = []
    for raw_line in df_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if line.startswith("COPY ") and not line.startswith("COPY --from="):
            parts = line.split()
            if len(parts) >= 3:
                src = parts[1].rstrip("/")
                cand = REPO_ROOT / src
                if cand.exists():
                    copied.add(cand.resolve())
        elif line.startswith(("CMD ", "ENTRYPOINT ")):
            bracket = line[line.find("[") :] if "[" in line else ""
            tokens: list[str] = []
            if bracket:
                try:
                    tokens = [str(t) for t in json.loads(bracket)]
                except json.JSONDecodeError:
                    tokens = []
            for idx, tok in enumerate(tokens):
                if tok == "-m" and idx + 1 < len(tokens):
                    entry_mods.append(tokens[idx + 1])
                elif ":" in tok and not tok.startswith("-"):
                    entry_mods.append(tok.split(":", 1)[0])
    # Dockerfile.lab is the shared base for gateway/orders/inventory/controller services
    if df_path.name == "Dockerfile.lab" and not entry_mods:
        entry_mods = [
            "lab.services.inventory.main",
            "lab.services.orders.main",
            "lab.services.gateway.main",
            "lab.controller.api",
        ]
    return copied, entry_mods


def _resolve_module(mod: str) -> Path | None:
    parts = mod.split(".")
    py_file = REPO_ROOT.joinpath(*parts).with_suffix(".py")
    if py_file.is_file():
        return py_file.resolve()
    init_file = REPO_ROOT.joinpath(*parts, "__init__.py")
    if init_file.is_file():
        return init_file.resolve()
    return None


def _transitive_first_party_files(entry_mods: list[str]) -> set[Path]:
    visited: set[Path] = set()
    queue: list[str] = list(entry_mods)
    seen_mods: set[str] = set()

    while queue:
        mod = queue.pop(0)
        if mod in seen_mods:
            continue
        seen_mods.add(mod)

        # Include parent package __init__.py files
        parts = mod.split(".")
        for i in range(1, len(parts) + 1):
            sub_mod = ".".join(parts[:i])
            resolved = _resolve_module(sub_mod)
            if resolved is None or resolved in visited:
                continue
            visited.add(resolved)
            tree = ast.parse(resolved.read_text(encoding="utf-8"), filename=str(resolved))
            for node in ast.walk(tree):
                imported: list[str] = []
                if isinstance(node, ast.Import):
                    imported = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module:
                    if node.level > 0:
                        pkg_parts = sub_mod.split(".")[: -node.level]
                        base = ".".join(pkg_parts)
                        imported = [f"{base}.{node.module}" if base else node.module]
                    else:
                        imported = [node.module]
                        for alias in node.names:
                            if alias.name != "*":
                                imported.append(f"{node.module}.{alias.name}")
                for target in imported:
                    root_pkg = target.split(".")[0]
                    if root_pkg in FIRST_PARTY_ROOTS and target not in seen_mods:
                        queue.append(target)
    return visited


def _is_covered_by_copy(file_path: Path, copied_paths: set[Path]) -> bool:
    for cp in copied_paths:
        if file_path == cp or cp in file_path.parents:
            return True
    return False


def test_every_dockerfile_copies_all_transitive_imports() -> None:
    """Every Dockerfile must COPY all first-party modules reachable from its entrypoint."""
    dockerfiles = sorted((REPO_ROOT / "infra").glob("Dockerfile*"))
    assert dockerfiles
    # Build effective COPY sets (inherit lab-base for gateway/orders/inventory)
    parsed = {df.name: _parse_dockerfile(df) for df in dockerfiles}
    lab_base_copies = parsed.get("Dockerfile.lab-base", (set(), []))[0]

    failures: dict[str, list[str]] = {}
    for df in dockerfiles:
        copied, entry_mods = parsed[df.name]
        if df.name in ("Dockerfile.gateway", "Dockerfile.inventory", "Dockerfile.orders"):
            copied = copied | lab_base_copies
        if not entry_mods:
            continue
        needed_files = _transitive_first_party_files(entry_mods)
        missing = sorted(
            str(f.relative_to(REPO_ROOT))
            for f in needed_files
            if not _is_covered_by_copy(f, copied)
        )
        if missing:
            failures[df.name] = missing
    assert failures == {}, f"Dockerfiles missing transitive first-party imports: {failures}"
