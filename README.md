# shortcuts
[![A0 Lite Plugin](https://api.agent-zero.ai/lite/plugins/badge.svg?repo=cheeseonamonkey/a0lite-shortcuts)](https://www.agent-zero.ai/p/lite/plugins/?repo=cheeseonamonkey/a0lite-shortcuts)

Single easy control surface for A0 Lite's commands, covering both faces: `a0lite <name>` from a shell and `/name` in the session.

- Choose what you want shown as a *CLI command* or a *slash command*.
- Automatic *tab completion* with bash/zsh.
- Hide commands entirely if you don't use them.
- Edit command descriptions.
- Set your own aliases, arguments, and keyboard shortcuts.


<details><summary>TUI controls</summary>

One:
<img width="901" height="173" alt="Screenshot_2026-12-22_23-38-32" src="https://github.com/user-attachments/assets/2df2e143-0706-42a4-9eb7-f532cbcd637e" />

List of all:
<img width="943" height="263" alt="Screenshot_2026-12-22_23-41-05" src="https://github.com/user-attachments/assets/07d184ad-e831-48b6-b268-72e7521909dd" />
</details>


## Installation

Requires [A0 Lite](https://github.com/agent0ai/a0lite) 0.13.1 or newer, below 1.0.

```sh
a0lite plugins install -y cheeseonamonkey/a0lite-shortcuts
```

If a session is already running, use `/reload` to load the plugin. Then run `a0lite shortcuts` or `/shortcuts` inside the session.

## Usage

**I'd strongly recommend just using the TUI:**

- `a0lite shortcuts` or `/shortcuts` inside the agent TUI will show all commands
  - pick a item,
  - toggle `cli`/`slash` to hide from view 
  - edit `alias`/`args`/`description`.
  - In the list:
    - press **c** to toggle `cli` and
    - **s** to toggle `slash` on the highlighted command without opening it.
    - open an item to expose more options.


CLI usage:

- `a0lite shortcuts set <command> <cli|slash|alias|args|description> <value>`
- `a0lite shortcuts sync | path | prune | edit`
- `a0lite shortcuts keys [set <key> <action> [description] | rm <key> | path]` — keyboard bindings

### The table

Internally, config is defined in a simple elegant CSV file, `~/.a0lite/shortcuts.csv`, one row per command.

| column | meaning |
| --- | --- |
| `command` | canonical command name |
| `cli` | `true`/`false` — runs as `a0lite <name>` from a shell |
| `slash` | `true`/`false` — runs as `/<name>` in the session (menu, `/help`, dispatch) |
| `aliases` | space-separated CLI-only short names |
| `args` | default arguments for an alias; arguments you type replace them |
| `description` | written once when the row is created |

Rows appear by themselves — first run, plugin install/remove/toggle, every exit and reload. Your cells are never overwritten; unknown columns survive.



## Notes:

### Defaults:

By default, plugin will seed:

- `/hide` and `/show` commands as it supercedes it.
- `acp` and `pipe` set to CLI commands only.
- also overrides/sets some default aliases:
- `a0lite c [command]` — continue the latest chat of this directory.
- `a0lite p <prompt>` — one headless turn; reply text on stdout, everything else on stderr. Also reads the prompt from stdin when no argument is given.
- `a0lite r` — alias for `resume`.
- `a0lite i` — alias for `info`.

### Also:
- Aliases work from a shell only (`a0lite c`, `-c`, `/c` all expand); `/c` in a session is unknown by design.
- Masking is spelling-proof: with `exit` masked from the CLI, `a0lite exit`, `a0lite --exit`, `a0lite ---exit` all answer `Unknown command`.
- Masking a command removes its bundled aliases too (`quit` rides with `exit`).
- `set` and the dialog apply at once in the session that made the change; a hand-edited CSV applies after `/reload`.
- `shortcuts` cannot be masked off both faces; `complete` keeps the shell face.
- `shortcuts edit` opens `$EDITOR` from a shell; inside a session it names the file instead.

## Hotkeys

The session box answers the keys you bind here before their built-in meaning; an unbound key behaves exactly as before. Bindings live in `~/.a0lite/hotkeys.csv` (`key,action,description`) and are managed from a shell with `a0lite shortcuts keys`, or in the dialog: `/shortcuts`, Enter on the `hotkeys` entry — there `a` adds, `d` removes, and `r` reloads the file. One binding per key: setting an existing key replaces its action. Changes write immediately. Hotkeys do not hide commands; command visibility remains exclusively in `shortcuts.csv`.

- `a0lite shortcuts keys` — list bindings (with a terminal, opens the editor).
- `a0lite shortcuts keys set <key> <action>` — bind. `<action>` is a command line to submit (e.g. `! pwd`, `/clear`), or the built-ins `history-up` / `history-down`. Setting an existing key replaces its action.
- `a0lite shortcuts keys rm <key>` — unbind. `a0lite shortcuts keys path` names the file.
- Keys are the input-box key names: `up`, `down`, `left`, `right`, `home`, `end`, `tab`, `enter`, `escape`, `cancel`, `undo`, `redo`, `backspace`, `delete`, `f2`–`f8`, and the decoded `ctrl+…` / `shift+…` variants listed by `a0lite shortcuts keys` errors.
- Up already browses this session's inputs by default (a parked draft is restored). Bind another key to `history-up` / `history-down` if you want a different one.

## Shell completions

A static words file, `~/.a0lite/shortcuts.words`, is refreshed whenever the table changes — no program runs per TAB.

Bash (`~/.bashrc`):

```sh
eval "$(a0lite completions bash)"
```

Zsh (`~/.zshrc`, after `compinit`):

```zsh
eval "$(a0lite completions zsh)"
```

Or as an autoloaded completion:

```sh
a0lite completions zsh > ~/.zsh/completions/_a0lite
```

<img src="https://cheeseonamonkey.goatcounter.com/count?p=/readme/a0lite-shortcuts" alt="">
