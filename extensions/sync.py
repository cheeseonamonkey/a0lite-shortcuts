"""The table keeps itself: rows appear as plugins change, and every process leaves it current."""

from core.extensions import Call, after

from . import table


@after("extensions.plugins.changed")
def changed(call: Call) -> None:
    """A plugin was installed, removed, updated or toggled: the table follows at once."""
    table.sync()


@after("extensions.commands.shutdown")
def stopping(call: Call) -> None:
    """Every process leaves the table current, a reload included."""
    table.sync()


@after("core.kernel.start")
async def starting(call: Call) -> None:
    """A session starts with a table that covers what its plugins bring."""
    table.sync()
