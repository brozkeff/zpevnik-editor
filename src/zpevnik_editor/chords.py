"""Detekce a vyhledávání pozic akordů v textu písně pro barevné zvýraznění."""

from __future__ import annotations

import re

# Jeden akord (včetně české notace H / Ami / Emi / Fis / Es / B / Bb / maj7 / sus4 / basu).
_CHORD_BODY = (
    r"(?:Es|As|[A-H](?:[#b♭♯]|is|es)?)"
    r"(?:maj|min|dim|aug|sus|add|mi|mol|dur|m|M|j|[+\-°øΔ])*"
    r"(?:\d{1,2})?"
    r"(?:(?:maj|min|dim|aug|sus|add|mi|m|M|[#b♭♯+\-])\d{0,2})*"
    r"(?:/\d{1,2})?"
    r"(?:/(?:Es|As|[A-H](?:[#b♭♯]|is|es)?))?"
)

_CHORD_TOKEN_RE = re.compile(rf"^{_CHORD_BODY}$")
_BRACKET_RE = re.compile(r"\[([^\[\]\r\n]+)\]")

# Pomocné tokeny povolené na samostatném akordovém řádku (taktové čáry, opakování, N.C.).
_CHORD_LINE_ALLOWED_EXTRAS_RE = re.compile(
    r"^(?:[|:/\-–—.,()]+|N\.?C\.?|\d+x|x\d+|\(\d+x\))$",
    re.IGNORECASE,
)

# Tokenizer pro samostatný akordový řádek.
_TOKEN_WITH_SPAN_RE = re.compile(r"\S+")

# Závorky obklopující samotný akord uvnitř řádku s akordy, např. `(A7)` nebo `|Emi|`.
_STRIP_WRAP_CHARS = "()|,.;:"


def is_chord_token(token: str) -> bool:
    """Vrátí True, pokud řetězec vypadá jako validní akord."""
    cleaned = token.strip()
    if not cleaned:
        return False
    return bool(_CHORD_TOKEN_RE.match(cleaned))


def _is_standalone_chord_line(line: str) -> list[tuple[int, int]] | None:
    """Pokud celý řádek obsahuje pouze akordy (a taktové/repeat značky), vrátí jejich spany."""
    stripped = line.strip()
    if not stripped:
        return None

    spans: list[tuple[int, int]] = []
    for match in _TOKEN_WITH_SPAN_RE.finditer(line):
        raw = match.group(0)
        start, end = match.start(), match.end()

        # Token ve hranatých závorkách (např. `[Emi]`)
        if raw.startswith("[") and raw.endswith("]") and is_chord_token(raw[1:-1]):
            spans.append((start, end))
            continue

        # Běžný token očištěný od okolních závorek / taktových čar
        inner = raw.strip(_STRIP_WRAP_CHARS)
        left_trim = len(raw) - len(raw.lstrip(_STRIP_WRAP_CHARS))
        right_trim = len(raw) - len(raw.rstrip(_STRIP_WRAP_CHARS))

        if inner and is_chord_token(inner):
            spans.append((start + left_trim, end - right_trim))
            continue

        if _CHORD_LINE_ALLOWED_EXTRAS_RE.match(raw):
            continue

        # Jakýkoli jiný textový token znamená, že nejde o čistě akordový řádek.
        return None

    return spans if spans else None


def find_chord_spans(text: str) -> list[tuple[int, int]]:
    """Najde všechny znakové rozsahy `(start, end)` akordů v celém textu písně.

    Podporuje:
    - samostatné řádky s akordy bez textu (např. `Dmi            A7`),
    - samostatné řádky s akordy v hranatých závorkách (např. `[Emi]   [H7]   [Emi]`),
    - inline akordy v hranatých závorkách uvnitř textu (např. `[Emi]Pěnu s rychnó [Hmi]jablečnó,`).
    """
    result: list[tuple[int, int]] = []
    offset = 0
    for line in text.splitlines(keepends=True):
        content = line.rstrip("\r\n")
        standalone = _is_standalone_chord_line(content)
        if standalone is not None:
            for start, end in standalone:
                result.append((offset + start, offset + end))
        else:
            for match in _BRACKET_RE.finditer(content):
                inner = match.group(1)
                if is_chord_token(inner):
                    result.append((offset + match.start(), offset + match.end()))
        offset += len(line)
    return result
