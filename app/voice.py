import asyncio
import base64
import random
from time import perf_counter

import nodriver as uc

from browser import load_js, run_js
from config import VOICE_TRANSCRIBE
from keyboard import click
from log import elapsed_ms, get_logger
from transcribe import transcribe

SPEEDS = (1, 1, 1.5)
MAX_WAIT = 120
LOAD_TIMEOUT = 20

log = get_logger("voice")
transcripts = {}
used_sources = []


async def grab_audio(tab, duration, speed):
    group = "voice"
    try:
        proto, _ = await tab.send(uc.cdp.runtime.evaluate(expression="HTMLMediaElement.prototype", object_group=group))
        media = await tab.send(uc.cdp.runtime.query_objects(prototype_object_id=proto.object_id, object_group=group))
        result, error = await tab.send(uc.cdp.runtime.call_function_on(
            function_declaration=load_js("voice_audio.js"),
            object_id=media.object_id,
            arguments=[uc.cdp.runtime.CallArgument(value=v) for v in (used_sources, duration, speed)],
            return_by_value=True,
            await_promise=True,
        ))
        if error:
            raise RuntimeError(error.exception.description if error.exception else error.text)
        return result.value
    finally:
        await tab.send(uc.cdp.runtime.release_object_group(object_group=group))


async def find_audio(tab, duration, speed, attempts=3):
    for attempt in range(attempts):
        if attempt:
            await asyncio.sleep(0.5)
        audio = await grab_audio(tab, duration, speed)
        if audio:
            used_sources.append(audio["src"])
            return audio
    return None


async def voice_state(tab, message):
    return await run_js(tab, "voice_state.js", id=message["id"])


async def wait_loaded(tab, message):
    state = await voice_state(tab, message)
    for _ in range(LOAD_TIMEOUT * 4):
        if not state or state["loaded"]:
            break
        await asyncio.sleep(0.25)
        state = await voice_state(tab, message)
    return state


async def listen(tab, message):
    state = await voice_state(tab, message)
    if not state:
        log.warning("Player de áudio não encontrado", hora=message["time"])
        return ""
    start = perf_counter()
    speed = random.choice(SPEEDS)
    audio = None
    autoplay = state["playing"]
    if state["loaded"] and not state["playing"]:
        audio = await find_audio(tab, state["duration"], speed, attempts=1)
        autoplay = audio is not None
    if not audio:
        if not state["playing"]:
            await click(tab, state["x"], state["y"])
        state = await wait_loaded(tab, message)
        if state and state["duration"]:
            audio = await find_audio(tab, state["duration"], speed)
    duration = (state or {}).get("duration") or message["duration"]
    log.info("Ouvindo áudio", duracao_s=round(duration, 1), velocidade=speed, emendado=autoplay)
    remaining = asyncio.sleep(max(0, min(duration / speed, MAX_WAIT) - (perf_counter() - start)))
    if not audio:
        await remaining
        log.warning("Áudio não transcrito", detalhe="áudio não encontrado na página")
        return ""
    text, _ = await asyncio.gather(transcribe(base64.b64decode(audio["data"])), remaining, return_exceptions=True)
    if isinstance(text, Exception):
        log.warning("Áudio não transcrito", erro=type(text).__name__, detalhe=str(text))
        return ""
    log.debug("Áudio ouvido", ms=elapsed_ms(start))
    return text


async def fill_voice(tab, messages, pending):
    pending_ids = {m["id"] for m in pending}
    for m in messages:
        if not m.get("voice"):
            continue
        if VOICE_TRANSCRIBE and m["id"] in pending_ids and m["id"] not in transcripts:
            transcripts[m["id"]] = await listen(tab, m)
        text = transcripts.get(m["id"])
        m["text"] = f"[áudio] {text}" if text else "[áudio sem transcrição]" if m["id"] in transcripts else "[áudio]"
