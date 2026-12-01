import json
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")


def env(name, default=None):
    value = os.getenv(name, "").strip() or default
    if value is None:
        raise SystemExit(f"Faltando {name} no .env (veja o .env.example)")
    return value


AI_BASE_URL = env("AI_BASE_URL")
AI_MODEL = env("AI_MODEL")
AI_API_KEY = env("AI_API_KEY", "none")
AI_EXTRA_BODY = json.loads(env("AI_EXTRA_BODY", "{}"))
AI_MAX_TOKENS = int(env("AI_MAX_TOKENS", "256"))
SENDER_NAME = env("SENDER_NAME", "")

BROWSER_PATH = env("BROWSER_PATH", "") or None
if BROWSER_PATH and not Path(BROWSER_PATH).is_file():
    raise SystemExit(f"Navegador não encontrado em BROWSER_PATH: {BROWSER_PATH}")

VOICE_TRANSCRIBE = env("VOICE_TRANSCRIBE", "true").lower() in ("true", "1", "yes", "sim")
WHISPER_MODEL = env("WHISPER_MODEL", "small")

LOG_LEVEL = env("LOG_LEVEL", "INFO").upper()
if LOG_LEVEL not in ("DEBUG", "INFO", "WARNING", "ERROR"):
    raise SystemExit(f"LOG_LEVEL inválido: {LOG_LEVEL} (use DEBUG, INFO, WARNING ou ERROR)")
