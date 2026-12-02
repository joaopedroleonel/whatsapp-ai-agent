import json
import re
from time import perf_counter

from openai import AsyncOpenAI, BadRequestError

import tools
from agent_config import AGENT
from config import AI_API_KEY, AI_BASE_URL, AI_MAX_TOKENS, AI_MODEL, SENDER_NAME
from log import elapsed_ms, get_logger

TEMPERATURE = 0.2
TIMEOUT = 60
MAX_TOOL_CALLS = 3
MARKERS = """
Sobre as mensagens do cliente: "[áudio] ..." é a transcrição de uma mensagem de voz. "[imagem]" vem com a imagem anexada \
quando ela é nova. "[vídeo]", "[documento: ...]", "[figurinha]", "[localização]", "[contato: ...]" e "[mensagem não \
suportada]" você não consegue abrir; se o conteúdo importar, diga isso ao cliente e peça para ele escrever. \
Se o cliente insistir em saber por que você não abre, explique que é por segurança: você não abre arquivos, vídeos e \
outros anexos, mas ele pode escrever, mandar um áudio ou uma foto. \
"[respondendo a: ...]" mostra a mensagem que o cliente citou."""
INSTRUCTIONS = AGENT["instructions"].strip() + "\n" + MARKERS
CACHE_PROMPT = "claude" in AI_MODEL.lower()
SENDER_PREFIX = re.compile(rf"^\s*\*?\[{re.escape(SENDER_NAME)}\]\*?[:\s]*") if SENDER_NAME else None

client = AsyncOpenAI(base_url=AI_BASE_URL, api_key=AI_API_KEY, timeout=TIMEOUT)
log = get_logger("ai")


def looks_like_tool_call(line):
    line = line.strip().strip("`")
    if not line.startswith("{"):
        return False
    try:
        data = json.loads(line)
    except ValueError:
        return False
    return isinstance(data, dict) and "name" in data and ("arguments" in data or "parameters" in data)


def strip_tool_text(text):
    lines = text.splitlines()
    kept = [line for line in lines if not looks_like_tool_call(line)]
    if len(kept) != len(lines):
        log.warning("Chamada de ferramenta escrita como texto removida da resposta")
    return "\n".join(kept).strip()


def strip_sender(text):
    while SENDER_PREFIX and SENDER_PREFIX.match(text):
        text = SENDER_PREFIX.sub("", text, count=1)
    return text


def history_turn(message):
    return ("assistant", strip_sender(message["text"])) if message["fromMe"] else ("user", message["text"])


def system_message():
    if CACHE_PROMPT:
        return {"role": "system", "content": [{"type": "text", "text": INSTRUCTIONS, "cache_control": {"type": "ephemeral"}}]}
    return {"role": "system", "content": INSTRUCTIONS}


def build_messages(history, pending, images=()):
    messages = [system_message()]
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
        model=AI_MODEL, messages=messages, temperature=TEMPERATURE, max_tokens=AI_MAX_TOKENS, extra_body=AGENT.get("extra_body", {}), **extra,
    )


def tool_request(message):
    return {
        "role": "assistant",
        "content": "",
        "tool_calls": [
            {"id": c.id, "type": "function", "function": {"name": c.function.name, "arguments": c.function.arguments}}
            for c in message.tool_calls
        ],
    }


async def reply(history, pending, images=(), chat=None):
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
    tokens_in = tokens_out = tokens_cached = calls = 0
    while True:
        if response.usage:
            tokens_in += response.usage.prompt_tokens or 0
            tokens_out += response.usage.completion_tokens or 0
            details = response.usage.prompt_tokens_details
            tokens_cached += (details.cached_tokens or 0) if details else 0
        choice = response.choices[0]
        if not choice.message.tool_calls:
            break
        messages.append(tool_request(choice.message))
        for call in choice.message.tool_calls:
            calls += 1
            messages.append({"role": "tool", "tool_call_id": call.id, "content": await tools.execute(call.function.name, call.function.arguments, {"contact": chat})})
        if calls >= MAX_TOOL_CALLS:
            log.warning("Limite de ferramentas atingido", chamadas=calls)
        response = await complete(messages, allow_tools=calls < MAX_TOOL_CALLS)
    answer = strip_tool_text(strip_sender((choice.message.content or "").strip()).strip())
    log.info(
        "Resposta gerada", ms=elapsed_ms(start), chars=len(answer), fim=choice.finish_reason,
        tokens_in=tokens_in or None, tokens_cache=tokens_cached or None, tokens_out=tokens_out or None, ferramentas=calls or None,
    )
    if choice.finish_reason == "length":
        log.warning("Resposta cortada", detalhe=f"atingiu AI_MAX_TOKENS={AI_MAX_TOKENS}")
    if not answer:
        log.warning("Resposta vazia da IA")
    log.debug("Texto da resposta", texto=answer)
    return answer
