import asyncio
import base64
from time import perf_counter

import nodriver as uc

from browser import load_js, run_js
from config import VOICE_TRANSCRIBE
from keyboard import click
from log import elapsed_ms, get_logger
from store import known_texts
from transcribe import transcribe

MAX_WAIT = 120
LOAD_TIMEOUT = 20
AUTOPLAY_WAIT = 2

log = get_logger("voice")
used_sources = []


async def grab_audios(tab, durations):
    group = "voice"
    try:
        proto, _ = await tab.send(uc.cdp.runtime.evaluate(expression="HTMLMediaElement.prototype", object_group=group))
        media = await tab.send(uc.cdp.runtime.query_objects(prototype_object_id=proto.object_id, object_group=group))
        result, error = await tab.send(uc.cdp.runtime.call_function_on(
            function_declaration=load_js("voice_audio.js"),
            object_id=media.object_id,
            arguments=[uc.cdp.runtime.CallArgument(value=v) for v in (used_sources, durations)],
            return_by_value=True,
            await_promise=True,
        ))
        if error:
            raise RuntimeError(error.exception.description if error.exception else error.text)
        used_sources.extend(a["src"] for a in result.value if a)
        return result.value
    finally:
        await tab.send(uc.cdp.runtime.release_object_group(object_group=group))


async def voice_state(tab, message):
    return await run_js(tab, "voice_state.js", id=message["id"])


async def wait_for(tab, message, condition, timeout):
    state = await voice_state(tab, message)
    for _ in range(int(timeout * 4)):
        if not state or condition(state):
            break
        await asyncio.sleep(0.25)
        state = await voice_state(tab, message)
    return state


async def play(tab, message, after_previous):
    state = await voice_state(tab, message)
    if state and after_previous and not state["playing"]:
        state = await wait_for(tab, message, lambda s: s["playing"], AUTOPLAY_WAIT)
    if not state:
        log.warning("Player de áudio não encontrado")
        return None
    autoplay = state["playing"] or state["loaded"]
    if not autoplay:
        await click(tab, state["x"], state["y"])
    state = await wait_for(tab, message, lambda s: s["loaded"], LOAD_TIMEOUT)
    if state and not autoplay:
        state = await wait_for(tab, message, lambda s: s["playing"], 3)
    log.info("Ouvindo áudio", duracao_s=round((state or {}).get("duration") or message["duration"], 1), emendado=autoplay)
    await wait_for(tab, message, lambda s: not s["playing"], MAX_WAIT)
    return state


async def listen(tab, voices):
    start = perf_counter()
    states = [await play(tab, m, after_previous=i > 0) for i, m in enumerate(voices)]
    durations = [s["duration"] if s else 0 for s in states]
    audios = await grab_audios(tab, durations)
    texts = []
    for audio in audios:
        if not audio:
            log.warning("Áudio não transcrito", detalhe="áudio não encontrado na página")
            texts.append("")
            continue
        try:
            texts.append(await transcribe(base64.b64decode(audio["data"])))
        except Exception as e:
            log.warning("Áudio não transcrito", erro=type(e).__name__, detalhe=str(e))
            texts.append("")
    log.debug("Áudios ouvidos", quantidade=len(voices), ms=elapsed_ms(start))
    return texts


async def fill_voice(tab, messages, pending):
    voices = [m for m in messages if m["kind"] == "voice"]
    known = known_texts([m["id"] for m in voices])
    pending_ids = {m["id"] for m in pending}
    new = [m for m in voices if m["id"] in pending_ids and m["id"] not in known]
    if VOICE_TRANSCRIBE and new:
        for m, text in zip(new, await listen(tab, new)):
            known[m["id"]] = f"[áudio] {text}" if text else "[áudio sem transcrição]"
    for m in voices:
        m["text"] = known.get(m["id"], "[áudio]")
