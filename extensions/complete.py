"""`complete` and `completions`: the words for shell completion, and the scripts that read them."""

from core import commands, ui
from core.commands import command

from . import table

BASH = """_a0lite_completions() {
    local cur="${COMP_WORDS[COMP_CWORD]}" cmd="${COMP_WORDS[1]}" words
    if (( COMP_CWORD == 1 )); then
        words=$(head -n1 '@WORDS@' 2>/dev/null)
    else
        words=$(sed -n "s/^${cmd}://p" '@WORDS@' 2>/dev/null)
    fi
    COMPREPLY=($(compgen -W "$words" -- "$cur"))
}
complete -F _a0lite_completions a0lite a0
"""

ZSH = """#compdef a0lite a0

_a0lite() {
    local -a cand
    if (( CURRENT == 2 )); then
        cand=(${(s: :)$(head -n1 '@WORDS@' 2>/dev/null)})
    else
        cand=(${(s: :)$(sed -n "s/^${words[2]}://p" '@WORDS@' 2>/dev/null)})
    fi
    compadd -a cand
}

if [ "$funcstack[1]" = "_a0lite" ]; then
    _a0lite "$@"
else
    compdef _a0lite a0lite a0
fi
"""


@command("complete", "Print words for shell completion: complete commands | complete options <command>")
def complete(args: str) -> None:
    """Words for the shell: the commands and aliases of this face, or a command's fixed first arguments."""
    word, _, rest = args.strip().partition(" ")
    if word == "commands":
        found = []
        for name, cmd in commands.list_commands().items():
            found.append(name)
            found.extend(token for token in table.cell(table.find(name), "aliases").split() if token not in found)
        ui.write(" ".join(found))
        return
    if word == "options":
        if (cmd := commands.find(rest.strip())) is not None and cmd.options:
            ui.write(" ".join(cmd.options))
        return
    raise ValueError("Usage: complete commands | complete options <command>")


@command("completions", "Print a shell completion script: completions bash | zsh")
def completions(args: str) -> None:
    """The script, reading the words file the table writes; nothing runs a program for a TAB."""
    shell = args.strip().lower()
    if shell == "bash":
        ui.write(BASH.replace("@WORDS@", str(table.WORDS)))
    elif shell == "zsh":
        ui.write(ZSH.replace("@WORDS@", str(table.WORDS)))
    else:
        raise ValueError("Usage: completions bash | zsh")
