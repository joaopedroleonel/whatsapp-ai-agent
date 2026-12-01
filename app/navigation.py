import asyncio
from time import perf_counter

from browser import check_selectors, run_js
from config import MAX_ARROWS, MAX_TABS, OPEN_TIMEOUT
from keyboard import press
from log import elapsed_ms, get_logger

log = get_logger("navigation")
checked_chat = False


async def focus_state(tab, name):
    return await run_js(tab, "focus_state.js", name=name)


async def close_popups(tab, name):
    for _ in range(3):
        state = await focus_state(tab, name)
        if not state["popup"]:
            return state
        log.info("Closing popup", popup=state["popup"])
        await press(tab, "Escape")
        await asyncio.sleep(0.5)
    raise RuntimeError(f"Popup did not close with Esc: {state['popup']}")


async def open_chat(tab, chat):
    name = chat["name"]
    start = perf_counter()
    tabs = arrows = 0

    state = await close_popups(tab, name)
    for _ in range(MAX_TABS):
        if state["focused"] is not None:
            break
        await press(tab, "Tab")
        tabs += 1
        state = await focus_state(tab, name)
    else:
        raise RuntimeError("Could not reach the chat list with TAB")

    for _ in range(MAX_ARROWS):
        if state["target"] is None:
            raise RuntimeError(f"Chat not found in the list: {name}")
        if state["focused"] == state["target"]:
            break
        await press(tab, "ArrowDown" if state["target"] > state["focused"] else "ArrowUp")
        arrows += 1
        state = await focus_state(tab, name)
    else:
        raise RuntimeError(f"Could not reach the chat with the arrow keys: {name}")

    await press(tab, "Enter")
    for _ in range(int(OPEN_TIMEOUT * 4)):
        state = await focus_state(tab, name)
        if state["chatOpen"] and state["selectedName"] == name:
            await asyncio.sleep(1)
            log.info("Chat opened", tabs=tabs, arrows=arrows, ms=elapsed_ms(start))
            await check_chat_selectors(tab)
            return
        await asyncio.sleep(0.25)
    raise RuntimeError(f"Chat did not open: {name}")


async def check_chat_selectors(tab):
    global checked_chat
    if not checked_chat:
        checked_chat = True
        await check_selectors(tab, "chat")


async def close_chat(tab):
    for presses in range(3):
        if not (await focus_state(tab, None))["chatOpen"]:
            log.debug("Chat closed", esc=presses)
            return
        await press(tab, "Escape")
        await asyncio.sleep(0.5)
    raise RuntimeError("Chat did not close with Esc")
