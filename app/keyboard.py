import asyncio
import random
from time import perf_counter

import nodriver as uc

from config import KEY_DELAY_MAX, KEY_DELAY_MIN
from human import char_delays
from layout import TYPOGRAPHY, strokes
from log import elapsed_ms, get_logger

SHIFT = 8
HOLD_MIN, HOLD_MAX = 0.04, 0.1

log = get_logger("keyboard")

KEYS = {
    "Tab": ("Tab", 9, None),
    "Enter": ("Enter", 13, "\r"),
    "Escape": ("Escape", 27, None),
    "ArrowUp": ("ArrowUp", 38, None),
    "ArrowDown": ("ArrowDown", 40, None),
}


async def key_event(tab, type_, key, code, vk, modifiers=0, text=None, location=None):
    await tab.send(uc.cdp.input_.dispatch_key_event(
        type_=type_, key=key, code=code, windows_virtual_key_code=vk, native_virtual_key_code=vk,
        modifiers=modifiers, text=text, unmodified_text=text, location=location,
    ))


async def stroke(tab, key, code, vk, text=None, shift=False):
    modifiers = SHIFT if shift else 0
    if shift:
        await key_event(tab, "rawKeyDown", "Shift", "ShiftLeft", 16, SHIFT, location=1)
    await key_event(tab, "keyDown" if text else "rawKeyDown", key, code, vk, modifiers, text)
    await asyncio.sleep(random.uniform(HOLD_MIN, HOLD_MAX))
    await key_event(tab, "keyUp", key, code, vk, modifiers)
    if shift:
        await key_event(tab, "keyUp", "Shift", "ShiftLeft", 16, location=1)


async def press(tab, name, times=1, shift=False):
    code, vk, text = KEYS[name]
    for _ in range(times):
        await stroke(tab, name, code, vk, text, shift)
        await asyncio.sleep(random.uniform(KEY_DELAY_MIN, KEY_DELAY_MAX))


async def click(tab, x, y):
    x += random.uniform(-4, 4)
    y += random.uniform(-3, 3)
    await tab.send(uc.cdp.input_.dispatch_mouse_event(type_="mouseMoved", x=x, y=y))
    await asyncio.sleep(random.uniform(0.08, 0.2))
    for type_ in ("mousePressed", "mouseReleased"):
        await tab.send(uc.cdp.input_.dispatch_mouse_event(
            type_=type_, x=x, y=y, button=uc.cdp.input_.MouseButton.LEFT, buttons=1 if type_ == "mousePressed" else 0,
            click_count=1,
        ))
        if type_ == "mousePressed":
            await asyncio.sleep(random.uniform(0.06, 0.14))


async def type_char(tab, char):
    if char == "\n":
        code, vk, text = KEYS["Enter"]
        await stroke(tab, "Enter", code, vk, text, shift=True)
        return
    keys = strokes(char)
    if keys is None:
        await tab.send(uc.cdp.input_.insert_text(text=char))
        return
    for key, code, vk, shift, text in keys:
        await stroke(tab, key, code, vk, text, shift)


def prepare(text):
    return text.translate(TYPOGRAPHY)


async def type_text(tab, text):
    start = perf_counter()
    fallback = 0
    for char, delay in zip(text, char_delays(text)):
        char_start = perf_counter()
        if char != "\n" and strokes(char) is None:
            fallback += 1
        await type_char(tab, char)
        await asyncio.sleep(max(0, delay - (perf_counter() - char_start)))
    ms = elapsed_ms(start)
    log.debug("Text typed", chars=len(text), ms=ms, cps=round(len(text) / max(ms / 1000, 0.001), 1), inserted=fallback)
