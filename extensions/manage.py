"""`shortcuts`: the command table — what runs where, with which aliases and default args,
and the keyboard bindings of the session box (`keys`).

With a terminal `shortcuts` is a dialog, the primary editor; without, it writes the table.
`sync`, `path`, `prune`, `set`, `edit` and `keys` work from anywhere.
"""

import os
import re
import subprocess

from core import config, ui
from core.commands import command
from extensions import chat
from extensions import input as box

from . import hotkeys, table

OPTIONS = {
    "sync": "Merge the registry into the table now: rows appear for new commands",
    "path": "Where the table is",
    "prune": "Drop the rows of commands that no longer exist",
    "set": "Set one cell: set <command> <cli|slash|alias|args|description> <value>",
    "edit": "Open the table in $EDITOR, from a shell",
    "keys": "Keyboard bindings: keys [set <key> <action> | rm <key> | path]",
}

ANSI = re.compile(r"\x1b\[[\d;]*m")  # a color or style code, which takes no room
HOTKEYS = "hotkeys"  # the menu entry that opens the bindings editor


def plain(text: str) -> str:
    """A choice word without its color codes."""
    return ANSI.sub("", text)


def dim(text: str) -> str:
    """Text in the rule's gray, for a row the table hides from both faces (box rows end in a reset)."""
    return ui.paint(text, "rule").removesuffix("\x1b[0m")


def stale() -> set[str]:
    """The rows whose command no longer exists."""
    return {table.cell(row, "command") for row in table.rows} - table.known()


def clashes() -> set[str]:
    """Aliases that collide with a command name or with another alias."""
    names, seen, found = table.known(), {}, set()
    for row in table.rows:
        for token in table.cell(row, "aliases").split():
            if token in names or (token in seen and seen[token] != table.cell(row, "command")):
                found.add(token)
            seen[token] = table.cell(row, "command")
    return found


def listing() -> list[tuple[str, str]]:
    """One menu entry per command, its state as the menu text; a command hidden from both faces is gray."""
    known, gone, clash = table.known(), stale(), clashes()
    order = sorted({table.cell(row, "command") for row in table.rows} | known)
    entries = []
    for name in order:
        cli, slash = table.masks(name)
        text = f"cli {'on' if cli else 'off'}  slash {'on' if slash else 'off'}"
        row = table.find(name)
        if row:
            if aliases := table.cell(row, "aliases"):
                text += "  alias " + " ".join(token + "!" * (token in clash) for token in aliases.split())
            if args := table.cell(row, "args"):
                text += f"  args {args}"
            text += "  — " + table.cell(row, "description")
        if not cli and not slash:
            text += "  · hidden"
        if name in gone:
            text += "  · gone"
        entries.append((dim(name), dim(text)) if not cli and not slash else (name, text))
    return entries


async def editor(name: str) -> None:
    """The fields of one command, toggled and edited, until the user goes back."""
    message = ""
    base = f"{name}: Enter toggles or edits, Esc goes back"
    while True:
        row = table.find(name)
        cli, slash = table.masks(name)
        choices = [
            ("cli", f"{'on' if cli else 'off'} — runs as `{name}` from a shell"),
            ("slash", f"{'on' if slash else 'off'} — runs as `/{name}` in the session"),
            ("alias", f"{table.cell(row, 'aliases') or 'none'} — CLI-only short names, space-separated"),
            ("args", f"{table.cell(row, 'args') or 'none'} — default args; arguments you type replace them"),
            ("description", table.cell(row, "description") or "none"),
            ("back", "to the list"),
        ]
        picked = await box.run(box.Box(label=base + ("\n" + message if message else ""), choices=choices))
        if picked in (None, "back"):
            return
        message = ""
        if picked in ("cli", "slash"):
            try:
                message = table.put(name, picked, "false" if (cli if picked == "cli" else slash) else "true") or ""
            except (LookupError, ValueError) as error:
                message = str(error)
        elif picked in ("alias", "args", "description"):
            column = "aliases" if picked == "alias" else picked
            labels = {
                "alias": f"Aliases for {name}, space-separated; empty clears",
                "args": f"Default args for {name}; empty clears",
                "description": "Description; empty clears",
            }
            if (text := await box.run(box.Box(label=labels[picked], text=table.cell(row, column)))) is not None:
                try:
                    message = table.put(name, column, text) or ""
                except (LookupError, ValueError) as error:
                    message = str(error)


async def dialog() -> None:
    """The primary editor: pick a command, then its fields. c and s toggle the highlighted one's masks;
    the `hotkeys` entry opens the keyboard bindings."""
    if not box.asking():
        for name, text in listing():
            label = plain(name)
            if not all(table.masks(label)):
                ui.write(ui.paint(f"{label:<14}", "rule") + ui.paint(plain(text), "rule"))
            else:
                ui.write(ui.paint(f"{label:<14}", "primary") + text)
        return ui.write(ui.paint(f"Table: {table.FILE}", "muted"))
    message = ""
    base = "Shortcuts: Enter edits · c cli · s slash · Esc closes"

    def menu() -> list[tuple[str, str]]:
        return [(HOTKEYS, "keyboard bindings for the session box"), *listing()]

    def quick(dialog_box: box.Box, key: str) -> bool:
        nonlocal message
        key = key.lower()
        if key not in ("c", "s"):
            return False
        shown = box.completions(dialog_box)
        if not shown:
            return True
        name = plain(shown[dialog_box.picked() or 0][0])
        if name == HOTKEYS:
            return True
        cli, slash = table.masks(name)
        column = "cli" if key == "c" else "slash"
        current = cli if column == "cli" else slash
        try:
            warn = table.put(name, column, "false" if current else "true")
            message = f"{name}: {column} {'off' if current else 'on'}" + (f" — {warn}" if warn else "")
        except (LookupError, ValueError) as error:
            message = str(error)
        dialog_box.choices = menu()
        dialog_box.label = base + ("\n" + message if message else "")
        return True

    while pick := await box.run(box.Box(label=base, choices=menu(), on_key=quick)):
        if plain(pick) == HOTKEYS:
            await hotkeys.dialog()
        else:
            await editor(plain(pick))


def set_cell(args: str) -> None:
    """`set <command> <column> <value>`."""
    name, _, rest = args.partition(" ")
    column, _, value = rest.partition(" ")
    if not name or not column:
        raise ValueError("Usage: shortcuts set <command> <cli|slash|alias|args|description> <value>")
    column = "aliases" if column == "alias" else column
    if warn := table.put(name, column, value):
        ui.write(ui.paint(warn, "warning"))
    ui.write(f"{name} {column}: {table.cell(table.find(name), column) or '(empty)'}")


def prune() -> None:
    """Drop the rows whose command no longer exists."""
    gone = stale()
    if not gone:
        return ui.write("Nothing to prune")
    table.rows[:] = [row for row in table.rows if table.cell(row, "command") not in gone]
    with config.locked():
        table.write()
    ui.write("Pruned: " + " ".join(sorted(gone)))


def edit() -> None:
    """Open the table in $EDITOR, from a shell; a session only names the file."""
    if chat.running:  # the session's box owns the terminal; an editor would fight it
        ui.write(f"The table: {table.FILE}")
        return ui.write("Run `shortcuts edit` from a shell, or edit the file and /reload")
    editor_name = os.environ.get("EDITOR") or os.environ.get("VISUAL") or "vi"
    if subprocess.run([editor_name, str(table.FILE)]).returncode:
        raise RuntimeError(f"{editor_name} came back with an error; the table is unchanged")
    table.reload()
    table.sync()


async def keys(args: str) -> None:
    """`shortcuts keys`: list bindings, or set/remove one."""
    hotkeys.ensure()
    word, _, rest = args.strip().partition(" ")
    if not word:
        if box.asking():
            return await hotkeys.dialog()
        found = sorted(hotkeys.rows, key=lambda row: hotkeys.cell(row, "key"))
        if not found:
            return ui.write("No hotkeys")
        widest = max(len(hotkeys.cell(row, "key")) for row in found)
        for row in found:
            key, action, description = (hotkeys.cell(row, name) for name in ("key", "action", "description"))
            ui.write(f"{key:<{widest}}  {action}" + (f" — {description}" if description else ""))
        return
    if word == "set":
        key, _, action = rest.partition(" ")
        if not key or not action.strip():
            raise ValueError("Usage: shortcuts keys set <key> <action>")
        try:
            hotkeys.put(key, action)
        except ValueError as error:
            raise ValueError(str(error)) from error
        return ui.write(f"{key} → {action.strip()}")
    if word == "rm":
        key = rest.strip()
        if not key:
            raise ValueError("Usage: shortcuts keys rm <key>")
        hotkeys.remove(key)
        return ui.write(f"Unbound {key}")
    if word == "path":
        return ui.write(str(hotkeys.FILE))
    raise ValueError(f"Unknown: {word}. It is keys [set | rm | path]")


@command("shortcuts", "The command table: what runs where, aliases and default args; `keys` binds session keys", options=OPTIONS)
async def manage(args: str) -> None:
    word, _, rest = args.strip().partition(" ")
    table.ensure()
    if not word:
        return await dialog()
    if word == "sync":
        added = table.sync()
        return ui.write(f"Synced, {added} new row{'s' * (added != 1)}: {table.FILE}")
    if word == "path":
        return ui.write(str(table.FILE))
    if word == "prune":
        return prune()
    if word == "set":
        return set_cell(rest)
    if word == "edit":
        return edit()
    if word == "keys":
        return await keys(rest)
    raise ValueError(f"Unknown: {word}. It is shortcuts [sync | path | prune | set | edit | keys]")


def both(name: str, cli: bool, slash: bool) -> list[str]:
    """Set both mask cells of one command, rolling back when a guard refuses the pair."""
    before = table.masks(name)
    done, warnings = [], []
    try:
        for column, value in (("cli", cli), ("slash", slash)):
            if warn := table.put(name, column, "true" if value else "false"):
                warnings.append(warn)
            done.append(column)
    except (LookupError, ValueError):
        for column in reversed(done):
            keep = before[0] if column == "cli" else before[1]
            table.put(name, column, "true" if keep else "false")
        raise
    return list(dict.fromkeys(warnings))


def fully_hidden() -> str:
    """The names the table hides from both faces, space-separated, or 'none'."""
    names = sorted(name for name in {table.cell(row, "command") for row in table.rows} if not any(table.masks(name)))
    return " ".join(names) or "none"


@command("hide", "Hide commands: hide <command>... from both faces, or hide cli|slash <command>...", options={"cli": "Only from the shell", "slash": "Only from the session"})
def hide(args: str) -> None:
    """Mask commands from both faces, or from the one named first."""
    table.ensure()
    word, _, rest = args.strip().partition(" ")
    column = word if word in ("cli", "slash") and rest.strip() else ""
    names = (rest if column else args).split()
    if not names:
        return ui.write("Hidden: " + fully_hidden())
    for name in names:
        if column:
            if warn := table.put(name, column, "false"):
                ui.write(ui.paint(warn, "warning"))
        else:
            for warn in both(name, False, False):
                ui.write(ui.paint(warn, "warning"))
        ui.write(f"Hidden: {name}")


@command("show", "Show hidden commands: show <command>... on both faces, or show cli|slash <command>...", options={"cli": "Only from the shell", "slash": "Only from the session"})
def show(args: str) -> None:
    """Unmask commands on both faces, or on the one named first."""
    table.ensure()
    word, _, rest = args.strip().partition(" ")
    column = word if word in ("cli", "slash") and rest.strip() else ""
    names = (rest if column else args).split()
    if not names:
        return ui.write("Hidden: " + fully_hidden())
    for name in names:
        if column:
            table.put(name, column, "true")
        else:
            both(name, True, True)
        ui.write(f"Shown: {name}")
