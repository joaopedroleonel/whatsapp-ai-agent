import json
from pathlib import Path
from time import perf_counter

import nodriver as uc

from config import BROWSER_PATH
from log import elapsed_ms, get_logger

WHATSAPP_URL = "https://web.whatsapp.com"
PROFILE_DIR = Path(__file__).parent / "browser-profile"
LOGIN_TIMEOUT = 300
JS_DIR = Path(__file__).parent / "js"
CHAT_LIST_ITEM = '[role="grid"] [role="row"], [data-testid^="list-item-"]'

log = get_logger("browser")
warned_fallbacks = set()
checked = set()


async def start_whatsapp():
    log.info("Abrindo navegador", navegador=BROWSER_PATH or "chrome automático", perfil=PROFILE_DIR)
    browser = await uc.start(user_data_dir=str(PROFILE_DIR), browser_executable_path=BROWSER_PATH, browser_args=["--mute-audio"])
    tab = await browser.get(WHATSAPP_URL)
    await allow_notifications(tab)
    log.info("Aguardando o WhatsApp Web", dica="leia o QR code se for pedido", timeout_s=LOGIN_TIMEOUT)
    start = perf_counter()
    await tab.select(CHAT_LIST_ITEM, timeout=LOGIN_TIMEOUT)
    log.info("WhatsApp Web carregado", ms=elapsed_ms(start))
    await check_selectors(tab, "lista")
    return browser, tab


async def allow_notifications(tab):
    try:
        await tab.send(uc.cdp.browser.set_permission(
            uc.cdp.browser.PermissionDescriptor(name="notifications"), uc.cdp.browser.PermissionSetting.GRANTED, origin=WHATSAPP_URL,
        ))
    except Exception as e:
        log.warning("Não foi possível liberar notificações", erro=type(e).__name__, detalhe=str(e))


def load_js(name):
    return (JS_DIR / name).read_text(encoding="utf-8")


async def run_js(tab, script, /, **args):
    start = perf_counter()
    wrapped = (
        f"(() => {{ const ARGS = {json.dumps(args)};\n{load_js('selectors.js')}\n"
        f"const value = (() => {{\n{load_js(script)}\n}})();\n"
        "return JSON.stringify({value, fallbacks: [...FALLBACKS]}); })()"
    )
    result = await tab.evaluate(wrapped, return_by_value=True)
    if not isinstance(result, str):
        raise RuntimeError(f"Falha ao executar {script}: {result}")
    log.debug("JS executado", script=script, ms=elapsed_ms(start))
    data = json.loads(result)
    for key in set(data["fallbacks"]) - warned_fallbacks:
        warned_fallbacks.add(key)
        log.warning("Seletor reserva em uso", chave=key, script=script)
    return data["value"]


async def check_selectors(tab, where):
    if where in checked:
        return
    checked.add(where)
    report = await run_js(tab, "selector_check.js")
    missing = [key for key, index in report.items() if index < 0]
    fallback = [key for key, index in report.items() if index > 0]
    if missing:
        log.error("Seletores não encontrados", onde=where, chaves=missing)
    if fallback:
        log.warning("Seletores usando reserva", onde=where, chaves=fallback)
    if not missing and not fallback:
        log.info("Seletores OK", onde=where, verificados=list(report))
