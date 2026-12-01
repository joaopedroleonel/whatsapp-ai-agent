CHARS = {" ": ("Space", 32, False)}
for c in "abcdefghijklmnopqrstuvwxyz":
    CHARS[c] = (f"Key{c.upper()}", ord(c.upper()), False)
    CHARS[c.upper()] = (f"Key{c.upper()}", ord(c.upper()), True)
for d in "0123456789":
    CHARS[d] = (f"Digit{d}", ord(d), False)
for d, c in zip("123457890", "!@#$%&*()"):
    CHARS[c] = (f"Digit{d}", ord(d), True)
for (code, vk), (normal, shifted) in {
    ("Minus", 189): "-_", ("Equal", 187): "=+", ("Comma", 188): ",<", ("Period", 190): ".>",
    ("Slash", 191): ";:", ("IntlRo", 193): "/?", ("Semicolon", 186): "çÇ", ("BracketRight", 221): "[{",
    ("Backslash", 220): "]}", ("Backquote", 192): "'\"", ("IntlBackslash", 226): "\\|",
}.items():
    CHARS[normal] = (code, vk, False)
    CHARS[shifted] = (code, vk, True)

DEAD = {"´": ("BracketLeft", 219, False), "`": ("BracketLeft", 219, True), "~": ("Quote", 222, False), "^": ("Quote", 222, True)}

COMPOSED = {
    "á": ("´", "a"), "é": ("´", "e"), "í": ("´", "i"), "ó": ("´", "o"), "ú": ("´", "u"),
    "à": ("`", "a"), "ã": ("~", "a"), "õ": ("~", "o"), "â": ("^", "a"), "ê": ("^", "e"), "ô": ("^", "o"),
}
COMPOSED |= {k.upper(): (accent, base.upper()) for k, (accent, base) in COMPOSED.items()}

TYPOGRAPHY = str.maketrans({"—": "-", "–": "-", "…": "...", "“": '"', "”": '"', "‘": "'", "’": "'", "\u00a0": " "})


def strokes(char):
    if char in CHARS:
        code, vk, shift = CHARS[char]
        return [(char, code, vk, shift, char)]
    if char in COMPOSED:
        accent, base = COMPOSED[char]
        dead_code, dead_vk, dead_shift = DEAD[accent]
        code, vk, shift = CHARS[base]
        return [("Dead", dead_code, dead_vk, dead_shift, None), (char, code, vk, shift, char)]
    return None
