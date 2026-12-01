import re
from pathlib import Path
from time import perf_counter

from openai import AsyncOpenAI

from config import (AI_API_KEY, AI_BASE_URL, AI_EXTRA_BODY, AI_HISTORY, AI_MAX_TOKENS, AI_MODEL, AI_TEMPERATURE, AI_TIMEOUT,
                    SENDER_NAME)
from log import elapsed_ms, get_logger

INSTRUCTIONS = (Path(__file__).parent / "prompts" / "instructions.md").read_text(encoding="utf-8")
client = AsyncOpenAI(base_url=AI_BASE_URL, api_key=AI_API_KEY, timeout=AI_TIMEOUT)
SENDER_PREFIX = re.compile(rf"^\s*\*?\[{re.escape(SENDER_NAME)}\]\*?[:\s]*") if SENDER_NAME else None

log = get_logger("ai")


def strip_sender(text):
    while SENDER_PREFIX and SENDER_PREFIX.match(text):
        text = SENDER_PREFIX.sub("", text, count=1)
    return text


def build_messages(history, pending):
    messages = [{"role": "system", "content": INSTRUCTIONS}]
    turns = [("assistant", strip_sender(m["text"])) if m["fromMe"] else ("user", m["text"]) for m in history] if AI_HISTORY else []
    turns += [("user", m["text"]) for m in pending]
    for role, text in turns:
        if messages[-1]["role"] == role:
            messages[-1]["content"] += f"\n{text}"
        else:
            messages.append({"role": role, "content": text})
    return messages


async def reply(history, pending):
    messages = build_messages(history, pending)
    log.debug("Calling AI", messages_sent=len(messages))
    start = perf_counter()
    response = await client.chat.completions.create(
        model=AI_MODEL,
        messages=messages,
        temperature=AI_TEMPERATURE,
        max_tokens=AI_MAX_TOKENS,
        extra_body=AI_EXTRA_BODY,
    )
    choice = response.choices[0]
    answer = strip_sender((choice.message.content or "").strip()).strip()
    usage = response.usage
    log.info(
        "Reply generated", ms=elapsed_ms(start), chars=len(answer), finish=choice.finish_reason,
        tokens_in=usage.prompt_tokens if usage else None, tokens_out=usage.completion_tokens if usage else None,
    )
    if choice.finish_reason == "length":
        log.warning("Reply truncated", detail=f"reached AI_MAX_TOKENS={AI_MAX_TOKENS}")
    if not answer:
        log.warning("Empty AI reply")
    log.debug("Reply text", text=answer)
    return answer
