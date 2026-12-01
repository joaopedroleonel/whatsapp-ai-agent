import asyncio
import io
import os
import threading
from time import perf_counter

from config import WHISPER_LANGUAGE, WHISPER_MODEL
from log import elapsed_ms, get_logger

os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

log = get_logger("transcribe")
_model = None
_lock = threading.Lock()


def load_model():
    global _model
    with _lock:
        if _model is None:
            from faster_whisper import WhisperModel
            start = perf_counter()
            _model = WhisperModel(WHISPER_MODEL, device="cpu", compute_type="int8")
            log.info("Whisper loaded", model=WHISPER_MODEL, ms=elapsed_ms(start))
    return _model


def preload():
    threading.Thread(target=load_model, daemon=True).start()


def _transcribe(data):
    segments, info = load_model().transcribe(io.BytesIO(data), language=WHISPER_LANGUAGE or None, vad_filter=True)
    return " ".join(s.text.strip() for s in segments).strip(), info.duration


async def transcribe(data):
    start = perf_counter()
    text, duration = await asyncio.to_thread(_transcribe, data)
    log.info("Voice transcribed", audio_s=round(duration, 1), ms=elapsed_ms(start), chars=len(text))
    log.debug("Transcript", text=text)
    return text
