---
name: shortcuts
description: The command table — which commands run from a shell, which as /commands in the session, CLI aliases and default args. Read when a command is missing, when asked to hide, show, alias or shorten commands, or before changing local/shortcuts.
---

# shortcuts

Commands can be masked per face and given CLI aliases. The table is `~/.a0lite/shortcuts.csv`, one row per command:

```csv
command,cli,slash,aliases,args,description
```

- `cli` — runs as `a0lite <name>` from a shell, the agent's shell, or a forwarded command.
- `slash` — runs as `/<name>` in the interactive session (menu, `/help`, dispatch).
- `aliases` — space-separated CLI-only short names, e.g. `r` on `resume`. `a0lite r`, `a0lite -r`, `a0lite /r` all expand.
- `args` — default arguments for the alias; arguments you type replace them.
- `description` — written once when the row is created.

## Using it

- `$A0LITE shortcuts` prints the whole table from a shell; in a session with a terminal it opens the dialog instead. In the dialog list, `c` toggles `cli` and `s` toggles `slash` on the highlighted command; rows hidden from both faces are gray and marked `· hidden`.
- `$A0LITE shortcuts set <command> <cli|slash> <true|false>` masks or unmasks a command; `set <command> alias "r i"` sets aliases; `set <command> args "high"` sets default args; `set <command> description "…"` sets text.
- `$A0LITE hide <command>...` masks a command on both faces and `$A0LITE show <command>...` restores it; put `cli` or `slash` first to change one face (`hide cli exit`). Both commands ship masked on both faces: enable them with `$A0LITE shortcuts set hide cli true` and `$A0LITE shortcuts set show cli true` when the user asks for them.
- `$A0LITE shortcuts path` names the file; `sync` merges new commands into it; `prune` drops rows of commands that no longer exist; `edit` opens an editor from a shell.
- A masked command answers `Unknown command: x` on that face. That is masking, not a bug: check `$A0LITE shortcuts` before telling the user a command does not exist.
- Aliases work only from a shell; typing `/r` in a session is unknown by design.
- `shortcuts set` inside a session applies at once; a hand edit of the file applies after `reload`.
- Rows appear by themselves as plugins are installed or removed; a row whose command is gone stays, marked `· gone`, until `shortcuts prune`.
## Hotkeys

Keyboard bindings for the session box live in `~/.a0lite/hotkeys.csv` and are managed with `$A0LITE shortcuts keys` (list / `set <key> <action>` / `rm <key>`), or through the `hotkeys` entry of the `/shortcuts` dialog. An action is a command line to submit, or `history-up` / `history-down` (what Up/Down do on the first line by default). A masked or missing command that a hotkey submits answers `Unknown command` like any other input. Hotkeys do not hide, show or otherwise modify commands; that is only the `shortcuts.csv` table.
