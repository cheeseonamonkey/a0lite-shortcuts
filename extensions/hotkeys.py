"""Persistent one-binding-per-key shortcuts for the session input box.

Bindings claim input keys only. They never change the command registry or hide commands.
"""

import csv
import io
import re

from core import config, paths, ui
from core.extensions import extensible
from extensions import input as inp
from extensions.input import recall

FILE = paths.HOME / "hotkeys.csv"
COLUMNS = ["key", "action", "description"]
KEYS = set(dict.fromkeys(inp.KEYS.values()))
ANSI = re.compile(r"\x1b\[[\d;]*m")

loaded = False
header: list[str] = list(COLUMNS)
rows: list[list[str]] = []


def plain(text: str) -> str:
    return ANSI.sub("", text)


def cell(row: list[str] | None, name: str) -> str:
    if row is None or name not in header:
        return ""
    index = header.index(name)
    return row[index] if index < len(row) else ""


def find(key: str) -> list[str] | None:
    return next((row for row in rows if cell(row, "key") == key), None)


@extensible
def ensure() -> None:
    """Load valid bindings once; duplicate keys use the last row."""
    global loaded, header, rows
    if loaded:
        return
    try:
        text = FILE.read_text(encoding="utf-8")
    except FileNotFoundError:
        loaded = True
        return
    except UnicodeDecodeError as error:
        raise ValueError(f"Hotkeys file is not valid UTF-8: {FILE}") from error
    try:
        parsed = list(csv.reader(io.StringIO(text), strict=True))
    except csv.Error as error:
        raise ValueError(f"Invalid hotkeys CSV: {FILE}") from error
    if not parsed:
        loaded = True
        return
    candidate = [name.strip() for name in parsed[0]]
    if candidate[:1] != ["key"] or not all(name in candidate for name in COLUMNS):
        raise ValueError(f"Invalid hotkeys CSV header: {FILE}")
    header = candidate
    unique: dict[str, list[str]] = {}
    for row in parsed[1:]:
        if row and row[0].strip():
            key = row[0].strip().lower()
            if key in KEYS:
                row[0] = key
                unique[key] = row
    rows = list(unique.values())
    loaded = True


def render() -> str:
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return out.getvalue()


def write() -> None:
    text = render()
    try:
        old = FILE.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        old = None
    if old != text:
        if old is not None:
            config.write(FILE.with_name(FILE.name + "-"), old)
        config.write(FILE, text)


@extensible
def reload() -> None:
    """Discard in-memory bindings and restore the saved file."""
    global loaded, header, rows
    loaded = False
    header, rows = list(COLUMNS), []
    ensure()


@extensible
def put(key: str, action: str, description: str = "") -> None:
    """Set one binding; an existing key is replaced, so only one row can apply."""
    ensure()
    key = key.strip().lower()
    if key not in KEYS:
        raise ValueError(f"Unknown key {key!r}. Keys: {', '.join(sorted(KEYS))}")
    action = action.strip()
    if not action:
        return remove(key)
    row = find(key)
    if row is None:
        row = [""] * len(header)
        row[header.index("key")] = key
        rows.append(row)
    while len(row) < len(header):
        row.append("")
    row[header.index("action")] = action
    row[header.index("description")] = description
    with config.locked():
        write()


@extensible
def remove(key: str) -> None:
    ensure()
    key = key.strip().lower()
    before = len(rows)
    rows[:] = [row for row in rows if cell(row, "key") != key]
    if len(rows) != before:
        with config.locked():
            write()


def apply(target, key: str) -> bool:
    """Apply a binding only to the main session input box, never to dialogs."""
    ensure()
    if not (inp.boxes and target is inp.boxes[0] and not target.label and target.choices is None and not target.secret):
        return False
    row = find(key)
    if row is None:
        return False
    action = cell(row, "action")
    if action == "history-up":
        recall(target, -1)
    elif action == "history-down":
        recall(target, 1)
    else:
        target.text = action
        target.cursor = len(action)
        target.anchor = None
        target.result = action
        target.done = True
    inp.refresh()
    return True


async def dialog() -> None:
    """Edit bindings: `a` selects add; `d` removes the highlighted binding; `r` reloads."""
    ensure()
    base = "Hotkeys: Enter edits/adds · a add · d remove · r reload · Esc closes"

    def menu() -> list[tuple[str, str]]:
        entries = [(cell(row, "key"), f"{cell(row, 'action')} — {cell(row, 'description')}") for row in rows]
        return [*entries, ("add", "bind a key to a command or an action")]

    def quick(target, key: str) -> bool:
        key = key.lower()
        shown = inp.completions(target)
        if key == "a":
            target.pick = len(menu()) - 1
            inp.refresh()
            return True
        if key == "d":
            if shown:
                name = plain(shown[target.picked() or 0][0])
                if name != "add":
                    remove(name)
                    target.choices = menu()
            return True
        if key == "r":
            reload()
            target.choices = menu()
            inp.refresh()
            return True
        return False

    while pick := await inp.run(inp.Box(label=base, choices=menu(), on_key=quick)):
        if plain(pick) == "add":
            line = await inp.run(inp.Box(label="Add: <key> <action> [description]"))
            if line:
                key, _, rest = line.strip().partition(" ")
                action, _, description = rest.partition(" ")
                try:
                    if not key or not action:
                        raise ValueError("Give a key, an action, and optionally a description")
                    put(key, action, description)
                except ValueError as error:
                    ui.write(ui.paint(str(error), "warning"))
            continue
        row = find(plain(pick))
        if row is None:
            continue
        action = await inp.run(inp.Box(label=f"Action for {cell(row, 'key')}: command line, history-up, or history-down", text=cell(row, "action")))
        if action is not None:
            try:
                put(cell(row, "key"), action, cell(row, "description"))
            except ValueError as error:
                ui.write(ui.paint(str(error), "warning"))


for key in KEYS:
    inp.on(key)(apply)
