"""The face filter: commands the table masks for the face that asks do not exist for it."""

from core.extensions import Call, after

from . import table


@after("core.commands.list_commands")
def hidden(call: Call) -> None:
    """Take the masked commands out of the registry the asking face sees.

    One hook for visibility and dispatch on both faces: the menu and /help read the registry,
    and find() consults it too. Never raises — every value was validated when the file was read.
    """
    if table.collecting:
        return
    table.ensure()
    session = table.face() == "session"
    for name, cmd in list(call.result.items()):
        if not table.masks(cmd.name)[1 if session else 0]:
            call.result.pop(name, None)
