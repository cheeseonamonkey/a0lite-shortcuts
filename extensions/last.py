"""`c`: continue the most recently updated saved chat of this directory."""

import json
from pathlib import Path

from core import paths
from core.commands import command

from extensions import chat

CHATS = paths.HOME / "chats"


def latest_in_dir(target: Path | None = None) -> str | None:
    """The id of the most recently updated saved chat whose cwd is `target` (default: this directory)."""
    target = (target or Path.cwd()).resolve()
    best = None  # (mtime, id)
    for meta_file in CHATS.glob("*/meta.json"):
        try:
            info = json.loads(meta_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        cwd = info.get("cwd") if isinstance(info, dict) else None
        if not isinstance(cwd, str):
            continue
        try:
            here = Path(cwd).resolve()
        except OSError:
            here = Path(cwd)
        if here != target:
            continue
        times = []
        for name in ("scrollback.jsonl", "meta.json"):
            try:
                times.append((meta_file.parent / name).stat().st_mtime)
            except OSError:
                pass
        if not times:
            continue
        updated = max(times)
        if best is None or updated > best[0]:
            best = (updated, meta_file.parent.name)
    return best[1] if best else None


@command("c", "Continue the last session of this directory: c [command to run in it]")
async def continue_last(args: str) -> None:
    if not (id := latest_in_dir()):
        raise LookupError("No saved chat in this directory. Start one with `a0lite`, then run `a0lite c` here.")
    await chat.resume(f"{id} {args}".strip())
