"""Discover patched Discord Phoenix executables across supported platforms."""

from __future__ import annotations

import os
from pathlib import Path

# Matches src/desktop/archive.ts in Vendicated/DiscordPhoenixPatcher.
EXECUTABLE_NAMES: dict[str, tuple[str, ...]] = {
    "win": ("DiscordDevelopment.exe", "Discord.exe"),
    "linux": ("DiscordDevelopment", "discord-phoenix"),
    "darwin": ("Discord Development", "Discord"),
}

_MACH_O_MAGICS = (
    b"\xfe\xed\xfa\xce",  # 32-bit BE
    b"\xce\xfa\xed\xfe",  # 32-bit LE
    b"\xfe\xed\xfa\xcf",  # 64-bit BE
    b"\xcf\xfa\xed\xfe",  # 64-bit LE
    b"\xca\xfe\xba\xbe",  # universal fat
    b"\xbe\xba\xfe\xca",
    b"\xca\xfe\xba\xbf",  # universal fat 64
    b"\xbf\xba\xfe\xca",
)

_SKIP_DIRS = {
    ".git",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    "rpc-cache",
    "logs",
}


def platform_name() -> str:
    import sys

    return {"win32": "win", "darwin": "darwin"}.get(sys.platform, "linux")


def binary_format(data: bytes) -> str | None:
    if data.startswith(b"MZ"):
        return "PE"
    if data.startswith(b"\x7fELF"):
        return "ELF"
    if data.startswith(_MACH_O_MAGICS):
        return "Mach-O"
    return None


def is_phoenix_executable(path: Path, check_magic: bool = True) -> bool:
    if not path.is_file() or path.name.endswith(".bak"):
        return False
    names = {n.lower() for group in EXECUTABLE_NAMES.values() for n in group}
    if path.name.lower() not in names:
        return False
    if not check_magic:
        return True
    with path.open("rb") as f:
        return binary_format(f.read(8)) is not None


def discover(paths: list[str], max_depth: int = 8) -> list[Path]:
    """Resolve file/directory arguments to existing Phoenix executables."""
    results: dict[Path, None] = {}
    for raw in paths:
        p = Path(raw).expanduser()
        if p.is_file():
            if not is_phoenix_executable(p):
                raise ValueError(f"Not a supported Phoenix executable: {p}")
            results[p.resolve()] = None
            continue
        if not p.is_dir():
            raise ValueError(f"Path does not exist: {p}")

        base_depth = len(p.resolve().parts)
        for root, dirs, files in os.walk(p):
            dirs[:] = [
                d
                for d in dirs
                if d not in _SKIP_DIRS and len(Path(root, d).resolve().parts) - base_depth < max_depth
            ]
            for name in files:
                candidate = Path(root, name)
                if is_phoenix_executable(candidate):
                    results[candidate.resolve()] = None
    return sorted(results)
