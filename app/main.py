import asyncio
from time import perf_counter
from urllib.parse import urlparse

from openai import APIError

import store
from agent_config import IGNORE_LISTS
from ai import reply
from browser import start_whatsapp
from config import AI_BASE_URL, AI_MODEL, SENDER_NAME
from conversation import read_messages, unanswered, wait_sent
from human import linger, poll_interval, reaction_delay
from keyboard import prepare, press, type_text
from log import chat_context, elapsed_ms, get_logger, setup_logging
from media import attach_images, describe
from navigation import close_chat, get_unread_chats, open_chat
from transcribe import preload
from voice import fill_voice

MAX_ROUNDS = 5
PURGE_INTERVAL = 24 * 60 * 60

log = get_logger("main")


async def handle_chat(tab, chat):
    await open_chat(tab, chat)
    try:
        return await answer_rounds(tab, chat["name"])
    finally:
        await close_chat(tab)


async def answer_rounds(tab, chat):
    answered = sent = rounds = 0
    seen = None
    while True:
        messages = await read_messages(tab)
        pending = unanswered(messages, seen)
        if not pending:
            break
        if rounds == MAX_ROUNDS:
            log.warning("Limite de rodadas atingido", pendentes=len(pending), rodadas=rounds)
            break
        rounds += 1
        if rounds > 1:
            log.info("Mensagens novas após a resposta", pendentes=len(pending), rodada=rounds)
        await fill_voice(tab, messages, pending)
        describe(messages)
        store.save_received(chat, pending)
        images = await attach_images(tab, pending)
        answer = await reply(store.history(chat, {m["id"] for m in pending}), pending, images, chat)
        answered += len(pending)
        seen = (seen or set()) | {m["id"] for m in messages}
        if not answer:
            log.info("Nada enviado", motivo="resposta vazia")
            break
        text = prepare(f"*[{SENDER_NAME}]*\n{answer}" if SENDER_NAME else answer)
        await type_text(tab, text)
        await press(tab, "Enter")
        sent_id = await wait_sent(tab, messages)
        if not sent_id:
            log.warning("Envio não confirmado", detalhe="parando para evitar resposta duplicada")
            break
        store.save_sent(chat, sent_id, text)
        sent += len(text)
        await asyncio.sleep(linger())
    return answered, sent, rounds


async def attend(tab, chat):
    with chat_context(chat["name"]):
        start = perf_counter()
        log.info("Atendimento iniciado", nao_lidas=chat["unread"])
        try:
            answered, sent, rounds = await handle_chat(tab, chat)
        except (RuntimeError, APIError) as e:
            log.error("Atendimento falhou", erro=type(e).__name__, detalhe=str(e), ms=elapsed_ms(start))
        else:
            log.info("Atendimento concluído", pendentes=answered, chars_enviados=sent, rodadas=rounds, ms=elapsed_ms(start))


async def stop_browser(browser):
    process = browser._process
    if not browser.stopped:
        browser.stop()
    if process:
        await process.wait()


def skip_listed(chats, ignored):
    kept, now_ignored = [], set()
    for chat in chats:
        lists = [name for name in chat.get("lists", []) if name.strip().casefold() in IGNORE_LISTS]
        if not lists:
            kept.append(chat)
            continue
        now_ignored.add(chat["name"])
        if chat["name"] not in ignored:
            log.info("Conversa ignorada", chat=chat["name"], lista=lists)
    ignored.intersection_update(now_ignored)
    ignored.update(now_ignored)
    return kept


def next_due(chats, due_at):
    now = perf_counter()
    names = {c["name"] for c in chats}
    for name in list(due_at):
        if name not in names:
            del due_at[name]
    for chat in chats:
        if chat["name"] not in due_at:
            delay = reaction_delay()
            due_at[chat["name"]] = now + delay
            log.debug("Aguardando para abrir", chat=chat["name"], espera_s=round(delay, 1))
    ready = [c for c in chats if due_at[c["name"]] <= now]
    return min(ready, key=lambda c: due_at[c["name"]]) if ready else None


def purge():
    removed = store.purge_inactive()
    if removed:
        log.info("Conversas antigas apagadas", quantidade=removed, inativas_dias=store.RETENTION_DAYS)
    return perf_counter()


async def main():
    setup_logging()
    log.info("Iniciando", modelo=AI_MODEL, api=urlparse(AI_BASE_URL).netloc)
    preload()
    last_purge = purge()
    browser, tab = await start_whatsapp()
    log.info("WhatsApp Web pronto", dica="feche o navegador ou aperte Ctrl+C para sair")
    due_at, ignored = {}, set()
    try:
        while not browser.stopped:
            if perf_counter() - last_purge > PURGE_INTERVAL:
                last_purge = purge()
            chats = skip_listed(await get_unread_chats(tab), ignored)
            log.debug("Verificação", nao_lidas=len(chats))
            chat = next_due(chats, due_at)
            if chat:
                log.info("Conversas não lidas", total=len(chats), fila=[c["name"] for c in chats])
                await attend(tab, chat)
                due_at.pop(chat["name"], None)
            await asyncio.sleep(poll_interval())
    except Exception:
        log.exception("Erro fatal")
        raise SystemExit(1)
    finally:
        log.info("Encerrando")
        await stop_browser(browser)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
