"""The command table: `shortcuts.csv` in the home folder — for every command whether it runs from a
shell and as a /command in the session, its CLI aliases and its default args.

The file is written by `sync` and edited by hand, by the TUI or by `shortcuts set`. Sync adds rows;
it never removes or overwrites one. Unknown columns and rows whose command is gone survive.
"""

import csv
import io

from core import commands, config, paths
from core.extensions import extensible

from extensions import chat, session

FILE = paths.HOME / "shortcuts.csv"
WORDS = paths.HOME / "shortcuts.words"
COLUMNS = ["command", "cli", "slash", "aliases", "args", "description"]
SEEDS = {  # the cells a row is created with, never touched again
    "resume": {"aliases": "r"},
    "info": {"aliases": "i"},
    "acp": {"slash": "false"},
    "pipe": {"slash": "false"},
    "c": {"slash": "false"},
    "p": {"slash": "false"},
    "complete": {"slash": "false"},
    "completions": {"slash": "false"},
    "hide": {"cli": "false", "slash": "false"},
    "show": {"cli": "false", "slash": "false"},
}
FOOTGUNS = {
    "continue": "masking it breaks /reload, which resumes the chat with `continue reloaded`",
    "reload": "without it there is no way to restart into changed files",
    "exit": "the usual way a session ends",
    "help": "the list of what exists",
}
AGENT_FACING = "image params title reasoning model provider info message goal statusline verbosity"
AGENT_WARNING = "the agent runs this with $A0LITE; masked, it cannot"

collecting = False  # the registry is being enumerated; the mask filter stands aside
header: list[str] = list(COLUMNS)
rows: list[list[str]] = []
loaded = False


def on(value: str) -> bool:
    """A mask cell's truth: on unless the word says off. Empty is on, the default."""
    return value.strip().lower() not in ("false", "0", "no", "off")


def cell(row: list[str] | None, name: str) -> str:
    """The named cell of a row, empty without the row or without the column."""
    if row is None or name not in header:
        return ""
    index = header.index(name)
    return row[index] if index < len(row) else ""


def find(name: str) -> list[str] | None:
    """The row of this command, or None."""
    return next((row for row in rows if cell(row, "command") == name), None)


def masks(name: str) -> tuple[bool, bool]:
    """(cli, slash): whether the command runs from a shell, and as a /command in the session."""
    row = find(name)
    return (on(cell(row, "cli")), on(cell(row, "slash"))) if row else (True, True)


@extensible
def face() -> str:
    """The face that asks: 'session' for the interactive session, 'cli' for a shell, a forwarded command, a worker."""
    return "session" if chat.running and session.captured.get() is None else "cli"


def ensure() -> None:
    """Read the file once for this process; a first missing one is written from the registry."""
    global loaded, header, rows
    if loaded:
        return
    loaded = True
    try:
        text = FILE.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        text = ""
    read = list(csv.reader(io.StringIO(text)))
    if read and read[0][:1] == ["command"]:
        header = [name.strip() for name in read[0]]
        rows = [row for row in read[1:] if row and row[0].strip()]
    if not rows:
        sync()


@extensible
def defaults(cmd: commands.Command) -> dict:
    """The cells the sync creates a row with: on for both faces, unless the command is cli-only, plus its seeds."""
    cells = {"cli": "true", "slash": "true", "aliases": "", "args": "", "description": cmd.description}
    if cmd._extras.get("shortcuts.cli_only"):
        cells["slash"] = "false"
    return {**cells, **SEEDS.get(cmd.name, {})}


def sync() -> int:
    """Merge the registry into the file — rows are added, never removed or overwritten. How many were added."""
    global collecting
    if collecting:
        return 0
    collecting = True
    added = 0
    try:
        ensure()
        for name, cmd in commands.list_commands().items():
            if find(name) is None:
                rows.append([name if column == "command" else defaults(cmd).get(column, "") for column in header])
                added += 1
        migrate()  # after the rows exist; config.forget takes its own lock
        with config.locked():
            write()
    finally:
        collecting = False
    return added


def migrate() -> None:
    """Take over what the replaced sessionnav plugin kept: its hidden commands, then its config key.

    Called outside the table's own lock: config.forget() locks config.json itself, and a second
    flock on the same directory in one process would wait forever.
    """
    old = config.load().get("sessionnav")
    if not isinstance(old, dict):
        return
    for name in old.get("hidden", []):
        if isinstance(name, str) and (row := find(name)) is not None:
            for column in ("cli", "slash"):
                if column in header:
                    row[header.index(column)] = "false"
    config.forget("sessionnav")


def render() -> str:
    """The table as CSV text."""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return out.getvalue()


def write() -> None:
    """Write the table and the completion words, keeping the previous table beside it."""
    text = render()
    try:
        old = FILE.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        old = None
    if old != text:
        if old is not None:
            config.write(FILE.with_name(FILE.name + "-"), old)
        config.write(FILE, text)
    refresh_words()


@extensible
def words() -> str:
    """The completion words: the first line all that run from a shell, then `<command>: <options>` lines."""
    global collecting
    collecting, aside = True, collecting
    try:
        names, options = [], []
        for name, cmd in commands.list_commands().items():
            if not masks(name)[0]:
                continue
            names.append(name)
            names.extend(cell(find(name), "aliases").split())
            if cmd.options:
                options.append(f"{name}: {' '.join(cmd.options)}")
        return " ".join(dict.fromkeys(names)) + "".join("\n" + line for line in options)
    finally:
        collecting = aside


def refresh_words() -> None:
    """The words file, written when it differs from what the table says."""
    try:
        old = WORDS.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        old = None
    if old != (text := words()):
        config.write(WORDS, text)


def warning(name: str, column: str, value: str) -> str | None:
    """What the user should know about this change, or None."""
    if column not in ("cli", "slash") or on(value):
        return None
    if name in FOOTGUNS:
        return f"{name}: {FOOTGUNS[name]}"
    if name in AGENT_FACING.split():
        return f"{name}: {AGENT_WARNING}"
    return None


@extensible
def guard(name: str, column: str, value: str) -> str | None:
    """Why this cell may not change, or None. The table's own command and the completion words stay reachable."""
    if column not in ("cli", "slash") or on(value):
        return None
    if name == "shortcuts" and not on(cell(find(name), "slash" if column == "cli" else "cli")):
        return f"shortcuts stays reachable from the shell or the session. The table itself: {FILE}"
    if name == "complete" and column == "cli":
        return "complete feeds the shell completions; it stays callable from a shell"
    return None


def normalized(column: str, value: str) -> str:
    """A cell value as the table keeps it."""
    if column in ("cli", "slash"):
        return "true" if on(value) else "false"
    if column == "aliases":
        return " ".join(token.lstrip("/-") for token in value.split())
    if column == "args":
        return " ".join(value.split())
    return value.strip()


def put(name: str, column: str, value: str) -> str | None:
    """Set one cell, creating the row for a command that has none. The warning about it, or None."""
    global collecting
    if column not in ("cli", "slash", "aliases", "args", "description"):
        raise ValueError(f"No column {column!r}. They are: cli, slash, aliases, args, description")
    if column not in header:
        raise ValueError(f"The table has no column {column!r}: {FILE}")
    if message := guard(name, column, value):
        raise ValueError(message)
    collecting, aside = True, collecting
    try:
        registry = commands.list_commands()
    finally:
        collecting = aside
    row = find(name)
    if row is None:
        if name not in registry:
            raise LookupError(f"No command {name!r}. `shortcuts` lists what there is")
        row = [name if one == "command" else defaults(registry[name]).get(one, "") for one in header]
        rows.append(row)
    index = header.index(column)
    while len(row) <= index:
        row.append("")
    row[index] = normalized(column, value)
    with config.locked():
        write()
    return warning(name, column, value)


def alias(token: str) -> tuple[str, list[str]] | None:
    """The command a CLI alias names and its default args, or None."""
    ensure()
    for row in rows:
        if token in cell(row, "aliases").split():
            return cell(row, "command"), cell(row, "args").split()
    return None


def known() -> set[str]:
    """Every command of the registry, whatever face it is masked for."""
    global collecting
    collecting, aside = True, collecting
    try:
        return set(commands.list_commands())
    finally:
        collecting = aside


def reload() -> None:
    """Read the file anew, as after an editor."""
    global loaded
    loaded = False
    ensure()
