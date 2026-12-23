"""`p`: one headless turn — the model's reply on standard output, everything else on standard error."""

import asyncio
import os
import sys

from core import kernel
from core.commands import command
from core.extensions import Call, after, before

from extensions import chat

output = None  # the real stdout while the turn runs


@before("extensions.progress.begin")
def quiet(call: Call) -> None:
    """No progress rows while `p` writes its answer."""
    if output is not None:
        call.result = None


@after("extensions.agent.say")
def printed(call: Call) -> None:
    """The model's reply text, as it is finished."""
    if output is None:
        return
    text = call.args[0] if call.args else call.kwargs.get("text", "")
    if text:
        output.write(text.encode("utf-8", errors="replace"))
        if not text.endswith("\n"):
            output.write(b"\n")
        output.flush()


@command("p", "Run one headless turn: p <prompt> (or pipe the prompt on standard input)")
async def headless(args: str) -> None:
    global output
    if chat.running:
        raise RuntimeError("p runs one headless turn from a shell; inside a session use message <text>")
    text = args.strip()
    if not text:
        if sys.stdin.isatty():
            raise ValueError("Usage: p <prompt> (or pipe the prompt on standard input)")
        text = (await asyncio.to_thread(sys.stdin.read)).strip()
    if not text:
        raise ValueError("No prompt given: p <prompt>, or pipe it on standard input")
    output = os.fdopen(os.dup(1), "wb")
    os.dup2(2, 1)  # stdout carries only the reply; everything else goes to stderr
    try:
        task = await kernel.answer(text, strict=True)
        await task
    finally:
        output.flush()
        output.close()
        output = None
