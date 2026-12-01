import asyncio

from browser import run_js
from config import SEND_WAIT
from log import get_logger

log = get_logger("conversation")


async def read_messages(tab):
    return await run_js(tab, "chat_messages.js")


def unanswered(messages, seen=None):
    if seen is None:
        last_mine = max((i for i, m in enumerate(messages) if m["fromMe"]), default=-1)
        pending = messages[last_mine + 1:]
    else:
        pending = [m for m in messages if not m["fromMe"] and m["id"] not in seen]
    log.debug("Messages read", messages=len(messages), pending=len(pending))
    for m in messages:
        if m.get("raw") is not None:
            log.warning("Unrecognized message header", raw=m["raw"])
    for m in pending:
        if m.get("voice"):
            log.debug("Pending voice message", time=m["time"], duration_s=m["duration"])
        elif m["text"]:
            log.debug("Pending message", time=m["time"], text=m["text"])
        else:
            log.warning("Message without text", time=m["time"], detail="probably media; sent empty to the AI")
    return pending


async def wait_sent(tab, before):
    known = {m["id"] for m in before}
    for _ in range(int(SEND_WAIT * 4)):
        if any(m["fromMe"] and m["id"] not in known for m in await read_messages(tab)):
            return True
        await asyncio.sleep(0.25)
    return False
