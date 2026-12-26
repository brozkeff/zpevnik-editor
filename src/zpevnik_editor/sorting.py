"""Pomocné funkce pro české abecední řazení (collation) a stav řazení tabulek."""

from __future__ import annotations

import locale
from functools import lru_cache

# Fallback českého pořadí písmen (použije se, pokud OS nemá locale cs_CZ.UTF-8).
_CS_SINGLE_ORDER: dict[str, int] = {}
_CS_ALPHABET = (
    ("a", "á", "à", "â", "ä", "ã"),
    ("b",),
    ("c",),
    ("č",),
    ("d", "ď"),
    ("e", "é", "ě", "è", "ê", "ë"),
    ("f",),
    ("g",),
    ("h",),
    # "ch" má vlastní pozici mezi "h" a "i" (kód 9)
    ("i", "í", "ì", "î", "ï"),
    ("j",),
    ("k",),
    ("l",),
    ("m",),
    ("n", "ň", "ñ"),
    ("o", "ó", "ò", "ô", "ö", "õ"),
    ("p",),
    ("q",),
    ("r",),
    ("ř",),
    ("s",),
    ("š",),
    ("t", "ť"),
    ("u", "ú", "ů", "ù", "û", "ü"),
    ("v",),
    ("w",),
    ("x",),
    ("y", "ý", "ÿ"),
    ("z",),
    ("ž",),
)

_rank = 0
for _group in _CS_ALPHABET:
    if _group == ("i", "í", "ì", "î", "ï"):
        _CH_RANK = _rank
        _rank += 1
    for _sub, _ch in enumerate(_group):
        _CS_SINGLE_ORDER[_ch] = _rank * 10 + _sub
    _rank += 1

_CS_LOCALE_CANDIDATES = (
    "cs_CZ.UTF-8",
    "cs_CZ.utf8",
    "cs_CZ",
    "Czech_Czechia.1250",
    "Czech",
)


@lru_cache(maxsize=1)
def _init_czech_locale() -> bool:
    """Pokusí se nastavit `LC_COLLATE` na české locale; vrátí True při úspěchu."""
    for candidate in _CS_LOCALE_CANDIDATES:
        try:
            locale.setlocale(locale.LC_COLLATE, candidate)
            return True
        except locale.Error:
            continue
    return False


def _fallback_cs_key(value: str) -> tuple[tuple[int, int, str], ...]:
    """Čistě pythonovský klíč pro české řazení včetně `ch` a diakritiky."""
    text = value.casefold()
    result: list[tuple[int, int, str]] = []
    i = 0
    length = len(text)
    while i < length:
        if i + 1 < length and text[i] == "c" and text[i + 1] == "h":
            result.append((_CH_RANK * 10, 0, "ch"))
            i += 2
            continue
        ch = text[i]
        if ch in _CS_SINGLE_ORDER:
            result.append((_CS_SINGLE_ORDER[ch], 0, ch))
        else:
            result.append((10_000 + ord(ch), 0, ch))
        i += 1
    return tuple(result)


def czech_sort_key(value: str) -> tuple[int, object]:
    """Vrátí řadicí klíč s českým collation (bez ohledu na velikost písmen).

    Prázdné řetězce jsou řazeny konzistentně před ostatní položky ve vzestupném směru.
    """
    if _init_czech_locale():
        return (0, locale.strxfrm(value.casefold()))
    return (0, _fallback_cs_key(value))


def cycle_sort_state(
    current_col: str | None,
    current_desc: bool,
    clicked_col: str,
) -> tuple[str, bool]:
    """Přepne stav řazení po kliknutí na záhlaví sloupce (vzestupně / sestupně)."""
    if current_col == clicked_col:
        return (clicked_col, not current_desc)
    return (clicked_col, False)


def sort_heading_text(
    base_label: str,
    col: str,
    active_col: str | None,
    desc: bool,
) -> str:
    """Vrátí popisek záhlaví sloupce doplněný o šipku směru řazení."""
    if col != active_col:
        return base_label
    arrow = "▼" if desc else "▲"
    return f"{base_label} {arrow}"
