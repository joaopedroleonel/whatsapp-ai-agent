import asyncio

from browser import run_js
from log import get_logger

SEND_WAIT = 5

log = get_logger("conversation")


async def read_messages(tab):
    return await run_js(tab, "chat_messages.js")


def unanswered(messages, seen=None):
    if seen is None:
        last_mine = max((i for i, m in enumerate(messages) if m["fromMe"]), default=-1)
        pending = messages[last_mine + 1:]
    else:
        pending = [m for m in messages if not m["fromMe"] and m["id"] not in seen]
    log.debug("Mensagens lidas", mensagens=len(messages), pendentes=len(pending))
    for m in pending:
        if m.get("voice"):
            log.debug("Áudio pendente", hora=m["time"], duracao_s=m["duration"])
        elif m["text"]:
            log.debug("Mensagem pendente", hora=m["time"], texto=m["text"])
        else:
            log.warning("Mensagem sem texto", hora=m["time"], detalhe="provavelmente mídia; vai vazia para a IA")
    return pending


async def wait_sent(tab, before):
    known = {m["id"] for m in before}
    for _ in range(SEND_WAIT * 4):
        if any(m["fromMe"] and m["id"] not in known for m in await read_messages(tab)):
            return True
        await asyncio.sleep(0.25)
    return False
