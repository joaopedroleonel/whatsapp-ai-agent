import json
import os
import re
import tomllib
from pathlib import Path
from time import perf_counter
from urllib.parse import quote

import httpx

from log import elapsed_ms, get_logger

TOOLS_FILE = Path(__file__).parent / "prompts" / "tools.toml"
TIMEOUT = 10
MAX_RESULT_CHARS = 4000
METHODS = {"GET", "POST", "PUT", "PATCH", "DELETE"}
PARAM_FIELDS = ("type", "description", "enum")
PLACEHOLDER = re.compile(r"(?<!\$)\{(\w+)\}")
ENV_VAR = re.compile(r"\$\{(\w+)\}")
CONFIRM_NOTE = " Antes de chamar, confirme os dados com o cliente e só siga se ele concordar."

log = get_logger("tools")


def with_env(value):
    if isinstance(value, dict):
        return {k: with_env(v) for k, v in value.items()}
    if isinstance(value, list):
        return [with_env(v) for v in value]
    if not isinstance(value, str):
        return value

    def replace(match):
        if match.group(1) not in os.environ:
            raise SystemExit(f"tools.toml usa ${{{match.group(1)}}}, mas essa variável não está no .env")
        return os.environ[match.group(1)]

    return ENV_VAR.sub(replace, value)


def placeholders(value):
    if isinstance(value, dict):
        return set().union(*map(placeholders, value.values()))
    if isinstance(value, list):
        return set().union(*map(placeholders, value))
    return set(PLACEHOLDER.findall(value)) if isinstance(value, str) else set()


def validate(spec):
    name = spec.get("name", "?")
    for field in ("name", "description", "url"):
        if not spec.get(field):
            raise SystemExit(f"tools.toml: ferramenta {name} sem '{field}'")
    method = spec.setdefault("method", "GET").upper()
    if method not in METHODS:
        raise SystemExit(f"tools.toml: método inválido em {name}: {method}")
    spec["method"] = method
    params = spec.setdefault("params", {})
    used = placeholders([spec["url"], spec.get("query", {}), spec.get("body", {}), spec.get("headers", {})])
    if unknown := used - params.keys():
        raise SystemExit(f"tools.toml: {name} usa {sorted(unknown)} sem declarar em params")
    if optional_in_url := [p for p in placeholders(spec["url"]) if not params[p].get("required")]:
        raise SystemExit(f"tools.toml: {name} usa {optional_in_url} na URL; esses params precisam de required = true")


def load(path=TOOLS_FILE):
    if not path.is_file():
        return {}
    with open(path, "rb") as file:
        specs = tomllib.load(file).get("tool", [])
    tools = {}
    for spec in specs:
        validate(spec)
        if spec["name"] in tools:
            raise SystemExit(f"tools.toml: ferramenta repetida: {spec['name']}")
        tools[spec["name"]] = with_env(spec)
    return tools


TOOLS = load()


def definitions():
    return [{
        "type": "function",
        "function": {
            "name": name,
            "description": spec["description"] + (CONFIRM_NOTE if spec.get("confirm") else ""),
            "parameters": {
                "type": "object",
                "properties": {p: {k: v for k, v in d.items() if k in PARAM_FIELDS} for p, d in spec["params"].items()},
                "required": [p for p, d in spec["params"].items() if d.get("required")],
            },
        },
    } for name, spec in TOOLS.items()]


def fill(value, args, in_url=False):
    if isinstance(value, dict):
        return {k: fill(v, args) for k, v in value.items()}
    if isinstance(value, list):
        return [fill(v, args) for v in value]
    if not isinstance(value, str):
        return value
    whole = PLACEHOLDER.fullmatch(value)
    if whole and not in_url:
        return args.get(whole.group(1))
    return PLACEHOLDER.sub(lambda m: quote(str(args.get(m.group(1), "")), safe="") if in_url else str(args.get(m.group(1), "")), value)


async def execute(name, arguments):
    spec = TOOLS.get(name)
    if not spec:
        return f"erro: ferramenta desconhecida: {name}"
    try:
        args = json.loads(arguments or "{}")
    except json.JSONDecodeError:
        return "erro: argumentos inválidos"
    if missing := [p for p, d in spec["params"].items() if d.get("required") and args.get(p) in (None, "")]:
        return f"erro: faltam os parâmetros {missing}"
    start = perf_counter()
    try:
        async with httpx.AsyncClient(timeout=spec.get("timeout", TIMEOUT)) as client:
            response = await client.request(
                spec["method"], fill(spec["url"], args, in_url=True),
                params={k: v for k, v in fill(spec.get("query", {}), args).items() if v not in (None, "")},
                headers=spec.get("headers"),
                json=fill(spec["body"], args) if "body" in spec else None,
            )
    except httpx.HTTPError as e:
        log.warning("Ferramenta falhou", nome=name, erro=type(e).__name__, detalhe=str(e), ms=elapsed_ms(start))
        return f"erro: {type(e).__name__}: {e}"
    text = response.text
    if len(text) > MAX_RESULT_CHARS:
        text = text[:MAX_RESULT_CHARS] + "\n... (resposta cortada)"
    log.info("Ferramenta chamada", nome=name, status=response.status_code, ms=elapsed_ms(start))
    log.debug("Resultado da ferramenta", argumentos=args, resultado=text)
    return f"HTTP {response.status_code}\n{text}"
