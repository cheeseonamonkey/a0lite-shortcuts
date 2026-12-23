# shortcuts DOX

## Purpose

`local/shortcuts`: one control surface over a0lite's command registry for both faces — which commands run from a shell (`cli`) and as `/commands` in the session (`slash`), their CLI aliases and default args. The table is `shortcuts.csv` in the instance home; it syncs itself from the registry and is edited by hand, by the TUI or by `shortcuts set`. Shell completions read the static words file the table writes.

## Ownership

| File | Owns |
| --- | --- |
| `extensions/table.py` | schema, `ensure()`, `sync()`, `write()`, `put()`, `masks()`, `alias()`, `known()`, `reload()`, the `@extensible` crossroads `face`, `defaults`, `guard`, `words` |
| `extensions/rewire.py` | `@before(core.kernel.run, order=-1)`: CLI alias expansion and default args (replace semantics) |
| `extensions/mask.py` | `@after(core.commands.list_commands)`: the face filter; never raises |
| `extensions/sync.py` | sync triggers: `extensions.plugins.changed`, `extensions.commands.shutdown`, `core.kernel.start` |
| `extensions/manage.py` | `/shortcuts`: TUI dialog (primary), table, `set`, `sync`, `path`, `prune`, `edit`, `keys`; `hide` and `show` commands |
| `extensions/complete.py` | `complete` and `completions` commands, completing from the live registry or the words file |
| `extensions/last.py` | `c`: the latest chat of this directory |
| `extensions/headless.py` | `p`: one headless turn, reply on stdout |
| `extensions/hotkeys.py` | keyboard bindings for the session box: `hotkeys.csv` model, the key dispatcher, the `keys` editor dialog |
| `skills/shortcuts/SKILL.md` | what the agent reads about using the table |
## Local Contracts

### Table (`shortcuts.csv`, `paths.HOME`)

- Header: `command,cli,slash,aliases,args,description`; unknown columns survive a rewrite. Rows are keyed by canonical command name; `cli`/`slash` are true/false (empty = on, the default). `aliases`: space-separated, CLI-only, leading `-`/`/` stripped. `args`: default args, replaced when the user types arguments. `description`: written at row creation only.
- Sync adds missing rows, never removes or overwrites. Seeds (`SEEDS`) apply at creation only: `resume`→`r`, `info`→`i`, `acp`/`pipe` slash off, this plugin's own `c`/`p`/`complete`/`completions` slash off, `hide`/`show` off both faces. A command whose plugin is off keeps its row, shown `· gone`; `shortcuts prune` drops it. Malformed rows are kept and read with defaults.
- Missing, unreadable or empty file → `sync()` from the registry; malformed rows are kept and read with defaults; boot never depends on the file.
- Writes: `config.locked()` + atomic `config.write`; the previous table is kept as `shortcuts.csv-`. `write()` refreshes `shortcuts.words` (line 1: cli-callable names + aliases; then `<command>: <options>` lines) only when it differs.
- Migration: `sessionnav` in `config.json` (`hidden` names) turns those rows off both faces, then is forgotten.

### Faces

- `face()` (`@extensible`) = `session` iff `chat.running and session.captured.get() is None`, else `cli`. Session: interactive session, `/help`, `/`-menu, `run_first`. CLI: shell one-shots, `--session=` forwarded, agent shell `$A0LITE …`, ACP workers, one-shot dialogs.
- `mask.py` filters the registry per face (visibility + dispatch, since `find` consults `list_commands`); it must never raise — all validation is at load. `collecting=True` makes it and `sync()` stand aside while the registry is enumerated.
- `rewire.py` runs ahead of `session.forward` (order 0) and `trust.ask` (1); single pass; alias wins collisions; the token is compared with leading `-`/`/` stripped, as dispatch strips them.

### Guards and warnings

- `guard()` (`@extensible`): `shortcuts` may not be masked off both faces; `complete` keeps `cli`. Refusal raises `ValueError` naming the table path.
- `warning()` names the footguns (`continue`, `reload`, `exit`, `help`) and agent-facing commands when masked.

### TUI (`manage.py`)

- `box.run` + choices: Enter returns the picked word. The main dialog lists one entry per row/command and takes `c` (`cli`) and `s` (`slash`) through `Box(on_key=quick)` to toggle the highlighted command without opening it; typing still filters and Enter opens the field dialog. Choice words of rows hidden from both faces are painted with the `rule` role (trailing reset stripped: box rows end in one) and carry `· hidden`.
- The field dialog loops the choices `cli`, `slash`, `alias`, `args`, `description`, `back`; text boxes pre-fill their current value. Guard refusals and warnings go in the dialog label (the box `note` is drawn only with no menu entries). No terminal → aligned table.
- `edit` runs `$EDITOR` only when not `chat.running` (the session box owns the tty).

### Extension points (in `table.py`, targets `plugins.local.shortcuts.extensions.table.*`)

- `face()`, `defaults(cmd)` (cells of a new row), `guard(name, column, value)`, `words()`.
- Convention: a command whose `Command._extras["shortcuts.cli_only"]` is true is created slash-off.

## Verification

- `a0lite info` shows `local/shortcuts`; the first command creates `shortcuts.csv`/`shortcuts.words`; alias, mask, TUI and words checks in an isolated `A0LITE_HOME`.
