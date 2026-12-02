import re
from pathlib import Path
from time import perf_counter

from openai import AsyncOpenAI, BadRequestError

import tools
from config import AI_API_KEY, AI_BASE_URL, AI_EXTRA_BODY, AI_MAX_TOKENS, AI_MODEL, SENDER_NAME
from log import elapsed_ms, get_logger

TEMPERATURE = 0.2
TIMEOUT = 60
MAX_TOOL_CALLS = 3
MARKERS = """
Sobre as mensagens do cliente: "[áudio] ..." é a transcrição de uma mensagem de voz. "[imagem]" vem com a imagem anexada \
quando ela é nova. "[vídeo]", "[documento: ...]", "[figurinha]", "[localização]", "[contato: ...]" e "[mensagem não \
suportada]" você não consegue abrir; se o conteúdo importar, diga isso ao cliente e peça para ele escrever. \
"[respondendo a: ...]" mostra a mensagem que o cliente citou. Respostas marcadas "[atendente humano]" foram escritas \
por uma pessoa da empresa, não por você; mantenha o que ela disse."""
INSTRUCTIONS = (Path(__file__).parent / "prompts" / "instructions.md").read_text(encoding="utf-8").rstrip() + "\n" + MARKERS
SENDER_PREFIX = re.compile(rf"^\s*\*?\[{re.escape(SENDER_NAME)}\]\*?[:\s]*") if SENDER_NAME else None

client = AsyncOpenAI(base_url=AI_BASE_URL, api_key=AI_API_KEY, timeout=TIMEOUT)
log = get_logger("ai")


def strip_sender(text):
    while SENDER_PREFIX and SENDER_PREFIX.match(text):
        text = SENDER_PREFIX.sub("", text, count=1)
    return text


def by_human(message):
    return message["fromMe"] and not message.get("byAgent") and not (SENDER_PREFIX and SENDER_PREFIX.match(message["text"]))


def history_turn(message):
    if not message["fromMe"]:
        return "user", message["text"]
    if by_human(message):
        return "assistant", f"[atendente humano] {message['text']}"
    return "assistant", strip_sender(message["text"])


def build_messages(history, pending, images=()):
    messages = [{"role": "system", "content": INSTRUCTIONS}]
    turns = [history_turn(m) for m in history]
    turns += [("user", m["text"]) for m in pending]
    for role, text in turns:
        if messages[-1]["role"] == role:
            messages[-1]["content"] += f"\n{text}"
        else:
            messages.append({"role": role, "content": text})
    if images:
        text = messages[-1]["content"]
        messages[-1]["content"] = [{"type": "text", "text": text}] + [{"type": "image_url", "image_url": {"url": url}} for url in images]
    return messages


async def complete(messages, allow_tools=True):
    extra = {"tools": tools.definitions(), "tool_choice": "auto" if allow_tools else "none"} if tools.TOOLS else {}
    return await client.chat.completions.create(
        model=AI_MODEL, messages=messages, temperature=TEMPERATURE, max_tokens=AI_MAX_TOKENS, extra_body=AI_EXTRA_BODY, **extra,
    )


def tool_request(message):
    return {
        "role": "assistant",
        "content": message.content or "",
        "tool_calls": [
            {"id": c.id, "type": "function", "function": {"name": c.function.name, "arguments": c.function.arguments}}
            for c in message.tool_calls
        ],
    }


async def reply(history, pending, images=()):
    messages = build_messages(history, pending, images)
    log.debug("Chamando a IA", mensagens_enviadas=len(messages), imagens=len(images), ferramentas=len(tools.TOOLS))
    start = perf_counter()
    try:
        response = await complete(messages)
    except BadRequestError as e:
        if not images:
            raise
        log.warning("Imagem não aceita pela IA", detalhe=str(e)[:200])
        messages = build_messages(history, pending)
        response = await complete(messages)
    tokens_in = tokens_out = calls = 0
    while True:
        if response.usage:
            tokens_in += response.usage.prompt_tokens or 0
            tokens_out += response.usage.completion_tokens or 0
        choice = response.choices[0]
        if not choice.message.tool_calls:
            break
        messages.append(tool_request(choice.message))
        for call in choice.message.tool_calls:
            calls += 1
            messages.append({"role": "tool", "tool_call_id": call.id, "content": await tools.execute(call.function.name, call.function.arguments)})
        if calls >= MAX_TOOL_CALLS:
            log.warning("Limite de ferramentas atingido", chamadas=calls)
        response = await complete(messages, allow_tools=calls < MAX_TOOL_CALLS)
    answer = strip_sender((choice.message.content or "").strip()).strip()
    log.info(
        "Resposta gerada", ms=elapsed_ms(start), chars=len(answer), fim=choice.finish_reason,
        tokens_in=tokens_in or None, tokens_out=tokens_out or None, ferramentas=calls or None,
    )
    if choice.finish_reason == "length":
        log.warning("Resposta cortada", detalhe=f"atingiu AI_MAX_TOKENS={AI_MAX_TOKENS}")
    if not answer:
        log.warning("Resposta vazia da IA")
    log.debug("Texto da resposta", texto=answer)
    return answer
