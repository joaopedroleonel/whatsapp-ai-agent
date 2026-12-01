from browser import run_js
from log import get_logger

MAX_IMAGES = 4
LABELS = {
    "image": "[imagem]",
    "video": "[vídeo]",
    "sticker": "[figurinha]",
    "location": "[localização]",
    "other": "[mensagem não suportada]",
}

log = get_logger("media")


def describe(messages):
    for m in messages:
        kind = m["kind"]
        if kind == "document":
            m["text"] = f"[documento: {m['name']}]"
        elif kind == "contact":
            m["text"] = f"[contato: {m['text']}]"
        elif kind in LABELS:
            m["text"] = f"{LABELS[kind]} {m['text']}".strip()
        if m.get("quote") and not m["text"].startswith("[respondendo a:"):
            m["text"] = f'[respondendo a: "{m["quote"]}"] {m["text"]}'


async def attach_images(tab, pending):
    images = []
    for m in [m for m in pending if m["kind"] == "image"][:MAX_IMAGES]:
        image = await run_js(tab, "image_data.js", id=m["id"])
        if not image:
            log.warning("Imagem não encontrada na página", hora=m["time"])
            continue
        log.info("Imagem anexada", kb=len(image["data"]) * 3 // 4 // 1024, dimensoes=f"{image['width']}x{image['height']}")
        images.append(f"data:{image['mime']};base64,{image['data']}")
    return images
