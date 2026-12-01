import asyncio
from time import perf_counter
from urllib.parse import urlparse

from openai import APIError

from ai import reply
from browser import start_whatsapp
from chat_list import get_unread_chats
from config import AI_BASE_URL, AI_HISTORY, AI_MODEL, CHECK_INTERVAL, MAX_ROUNDS, SENDER_NAME, VOICE_TRANSCRIBE
from conversation import read_messages, unanswered, wait_sent
from human import linger, poll_interval, reaction_delay
from keyboard import prepare, press, type_text
from log import chat_context, elapsed_ms, get_logger, setup_logging
from navigation import close_chat, open_chat
from transcribe import preload
from voice import fill_voice

log = get_logger("main")


async def handle_chat(tab, chat):
    await open_chat(tab, chat)
    try:
        return await answer_rounds(tab)
    finally:
        await close_chat(tab)


async def answer_rounds(tab):
    answered = sent = rounds = 0
    seen = None
    while True:
        messages = await read_messages(tab)
        pending = unanswered(messages, seen)
        if not pending:
            break
        if rounds == MAX_ROUNDS:
            log.warning("Round limit reached", pending=len(pending), rounds=rounds)
            break
        rounds += 1
        if rounds > 1:
            log.info("New messages after reply", pending=len(pending), round=rounds)
        await fill_voice(tab, messages, pending)
        pending_ids = {m["id"] for m in pending}
        answer = await reply([m for m in messages if m["id"] not in pending_ids], pending)
        answered += len(pending)
        seen = (seen or set()) | {m["id"] for m in messages}
        if not answer:
            log.info("Nothing sent", reason="empty reply")
            break
        text = prepare(f"*[{SENDER_NAME}]*\n{answer}" if SENDER_NAME else answer)
        await type_text(tab, text)
        await press(tab, "Enter")
        if not await wait_sent(tab, messages):
            log.warning("Sent message not confirmed", detail="stopping to avoid a duplicate reply")
            break
        sent += len(text)
        await asyncio.sleep(linger())
    return answered, sent, rounds


async def attend(tab, chat):
    with chat_context(chat["name"]):
        start = perf_counter()
        log.info("Chat started", unread=chat["unread"])
        try:
            answered, sent, rounds = await handle_chat(tab, chat)
        except (RuntimeError, APIError) as e:
            log.error("Chat failed", error=type(e).__name__, detail=str(e), ms=elapsed_ms(start))
        else:
            log.info("Chat finished", pending=answered, chars_sent=sent, rounds=rounds, ms=elapsed_ms(start))


async def stop_browser(browser):
    process = browser._process
    if not browser.stopped:
        browser.stop()
    if process:
        await process.wait()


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
            log.debug("Waiting before opening", chat=chat["name"], delay_s=round(delay, 1))
    ready = [c for c in chats if due_at[c["name"]] <= now]
    return min(ready, key=lambda c: due_at[c["name"]]) if ready else None


async def main():
    setup_logging()
    log.info("Starting", model=AI_MODEL, api=urlparse(AI_BASE_URL).netloc, history=AI_HISTORY, interval_s=CHECK_INTERVAL,
             voice=VOICE_TRANSCRIBE)
    if VOICE_TRANSCRIBE:
        preload()
    browser, tab = await start_whatsapp()
    log.info("WhatsApp Web ready", hint="close the browser or press Ctrl+C to exit")
    due_at = {}
    try:
        while not browser.stopped:
            chats = [c for c in await get_unread_chats(tab) if c["name"]]
            log.debug("Check", unread=len(chats))
            chat = next_due(chats, due_at)
            if chat:
                log.info("Unread chats", total=len(chats), queue=[c["name"] for c in chats])
                await attend(tab, chat)
                due_at.pop(chat["name"], None)
            await asyncio.sleep(poll_interval())
    except Exception:
        log.exception("Fatal error")
        raise SystemExit(1)
    finally:
        log.info("Shutting down")
        await stop_browser(browser)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
