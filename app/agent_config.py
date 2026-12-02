import tomllib
from pathlib import Path

AGENT_FILE = Path(__file__).parent / "prompts" / "agent.toml"


def read(path=AGENT_FILE):
    if not path.is_file():
        raise SystemExit(f"Faltando {path.name} em app/prompts (copie o agent.example.toml)")
    try:
        with open(path, "rb") as file:
            data = tomllib.load(file)
    except tomllib.TOMLDecodeError as e:
        raise SystemExit(f"Erro em {path.name}: {e}")
    if not str(data.get("instructions", "")).strip():
        raise SystemExit(f"{path.name}: falta o texto em instructions = '''...'''")
    if not isinstance(data.get("extra_body", {}), dict):
        raise SystemExit(f"{path.name}: extra_body precisa ser uma tabela [extra_body]")
    return data


AGENT = read()
