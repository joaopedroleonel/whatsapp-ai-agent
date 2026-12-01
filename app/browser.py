import json
from pathlib import Path
from time import perf_counter
from urllib.parse import urlparse

import nodriver as uc

from config import BROWSER_PATH, BROWSER_PROFILE_DIR, LOGIN_TIMEOUT, WHATSAPP_URL
from log import elapsed_ms, get_logger

JS_DIR = Path(__file__).parent / "js"
CHAT_LIST_ITEM = '[role="grid"] [role="row"], [data-testid^="list-item-"]'

log = get_logger("browser")
warned_fallbacks = set()


async def start_whatsapp():
    log.info("Opening browser", browser=BROWSER_PATH or "auto-detected chrome", profile=BROWSER_PROFILE_DIR)
    browser = await uc.start(
        user_data_dir=str(BROWSER_PROFILE_DIR), browser_executable_path=BROWSER_PATH, browser_args=["--mute-audio"],
    )
    tab = await browser.get(WHATSAPP_URL)
    await allow_notifications(tab)
    log.info("Waiting for WhatsApp Web", hint="scan the QR code if prompted", timeout_s=LOGIN_TIMEOUT)
    start = perf_counter()
    await tab.select(CHAT_LIST_ITEM, timeout=LOGIN_TIMEOUT)
    log.info("WhatsApp Web loaded", ms=elapsed_ms(start))
    log.debug("Notification permission", value=await tab.evaluate("Notification.permission"))
    await check_selectors(tab, "chat list")
    return browser, tab


async def allow_notifications(tab):
    url = urlparse(WHATSAPP_URL)
    try:
        await tab.send(uc.cdp.browser.set_permission(
            uc.cdp.browser.PermissionDescriptor(name="notifications"),
            uc.cdp.browser.PermissionSetting.GRANTED,
            origin=f"{url.scheme}://{url.netloc}",
        ))
    except Exception as e:
        log.warning("Could not allow notifications", error=type(e).__name__, detail=str(e))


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
        raise RuntimeError(f"Failed to run {script}: {result}")
    log.debug("JS executed", script=script, ms=elapsed_ms(start))
    data = json.loads(result)
    for key in set(data["fallbacks"]) - warned_fallbacks:
        warned_fallbacks.add(key)
        log.warning("Selector fallback used", key=key, script=script)
    return data["value"]


async def check_selectors(tab, where):
    report = await run_js(tab, "selector_check.js")
    missing = [key for key, index in report.items() if index < 0]
    fallback = [key for key, index in report.items() if index > 0]
    if missing:
        log.error("Selectors not found", where=where, keys=missing)
    if fallback:
        log.warning("Selectors using fallback", where=where, keys=fallback)
    if not missing and not fallback:
        log.info("Selectors OK", where=where, checked=list(report))
