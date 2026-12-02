import tomllib
from pathlib import Path

AGENT_FILE = Path(__file__).parent / "settings" / "agent.toml"


def read(path=AGENT_FILE):
    if not path.is_file():
        raise SystemExit(f"Faltando {path.name} em app/settings (copie o agent.example.toml)")
    try:
        with open(path, "rb") as file:
            data = tomllib.load(file)
    except tomllib.TOMLDecodeError as e:
        raise SystemExit(f"Erro em {path.name}: {e}")
    if not str(data.get("instructions", "")).strip():
        raise SystemExit(f"{path.name}: falta o texto em instructions = '''...'''")
    if not isinstance(data.get("extra_body", {}), dict):
        raise SystemExit(f"{path.name}: extra_body precisa ser uma tabela [extra_body]")
    lists = data.setdefault("ignore_lists", [])
    if not isinstance(lists, list) or not all(isinstance(name, str) for name in lists):
        raise SystemExit(f'{path.name}: ignore_lists precisa ser uma lista de nomes, ex.: ignore_lists = ["Suporte"]')
    words = data.setdefault("hotwords", [])
    if not isinstance(words, list) or not all(isinstance(word, str) for word in words):
        raise SystemExit(f'{path.name}: hotwords precisa ser uma lista de palavras, ex.: hotwords = ["Minha Loja"]')
    return data


AGENT = read()
IGNORE_LISTS = {name.strip().casefold() for name in AGENT["ignore_lists"] if name.strip()}
HOTWORDS = ", ".join(word.strip() for word in AGENT["hotwords"] if word.strip()) or None
