"""CLI aliases: a shell's first word becomes the command it names, with its default args."""

from core.extensions import Call, before

from . import table


@before("core.kernel.run", order=-1)  # ahead of the session that takes a command sent to it
def expand(call: Call) -> None:
    """Rewrite a CLI alias into its command; arguments the user typed replace the default ones.

    The token matches with every leading `-` and `/` stripped, as dispatch strips them, so
    `a0lite c`, `-c` and `/c` are one alias. An alias wins over a command of the same name.
    """
    argv = call.args[0]
    if not argv:
        return
    table.ensure()
    if found := table.alias(argv[0].lstrip("/-")):
        name, args = found
        argv[:] = [name, *(argv[1:] or args)]
