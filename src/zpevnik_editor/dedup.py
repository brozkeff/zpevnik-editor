"""Normalizace textů a vyhledávání podobných (duplicitních) písní."""

from __future__ import annotations

import difflib
import re
import unicodedata
from dataclasses import dataclass

from zpevnik_editor.models import Song

_LEADING_NUM_RE = re.compile(r"^\s*\d+[.)]?\s*")
_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")
_CHORD_BRACKET_RE = re.compile(r"\[[^\]]{1,12}\]")


def strip_diacritics(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def normalize_title(title: str) -> str:
    """Normalizuje název písně pro porovnání (bez čísla, diakritiky, interpunkce)."""
    without_num = _LEADING_NUM_RE.sub("", title)
    plain = strip_diacritics(without_num).lower()
    # Ponecháváme konzervativní normalizaci pouze na diakritiku a mezery.
    return _NON_ALNUM_RE.sub(" ", plain).strip()


def normalize_author(author: str) -> str:
    plain = strip_diacritics(author).lower()
    return _NON_ALNUM_RE.sub(" ", plain).strip()


def normalize_lyrics(songtext: str) -> str:
    """Extrahuje zjednodušený text písně bez akordů v závorkách a nadbytečných mezer."""
    no_inline = _CHORD_BRACKET_RE.sub(" ", songtext)
    plain = strip_diacritics(no_inline).lower()
    return _NON_ALNUM_RE.sub(" ", plain).strip()


def compute_song_similarity(left: Song, right: Song) -> float:
    """Spočítá podobnost dvou písní v intervalu `[0.0, 1.0]`."""
    title_l = normalize_title(left.title)
    title_r = normalize_title(right.title)
    if not title_l or not title_r:
        return 0.0

    title_score = difflib.SequenceMatcher(None, title_l, title_r).ratio()
    if title_score < 0.72:
        return title_score * 0.6

    author_l = normalize_author(left.author)
    author_r = normalize_author(right.author)
    if author_l and author_r:
        author_score = difflib.SequenceMatcher(None, author_l, author_r).ratio()
    else:
        author_score = 0.5

    lyrics_l = normalize_lyrics(left.songtext)[:800]
    lyrics_r = normalize_lyrics(right.songtext)[:800]
    if lyrics_l and lyrics_r:
        lyrics_score = difflib.SequenceMatcher(None, lyrics_l, lyrics_r).ratio()
    else:
        lyrics_score = 0.5 if not lyrics_l and not lyrics_r else 0.0

    return 0.45 * title_score + 0.15 * author_score + 0.40 * lyrics_score


@dataclass(frozen=True, slots=True)
class DuplicateCandidate:
    """Kandidát na duplicitní pár písní."""

    song_a: Song
    song_b: Song
    score: float
    reason: str


def find_cross_db_duplicates(
    only_a: list[Song],
    only_b: list[Song],
    threshold: float = 0.78,
) -> list[DuplicateCandidate]:
    """Najde kandidáty na duplicity mezi písněmi, které se vyskytují jen v A a jen v B."""
    candidates: list[DuplicateCandidate] = []
    # Předindexování po prvních 2 znacích / celém normalizovaném názvu pro rychlost.
    by_prefix: dict[str, list[Song]] = {}
    for song_b in only_b:
        norm_b = normalize_title(song_b.title)
        if not norm_b:
            continue
        prefix = norm_b[:2]
        by_prefix.setdefault(prefix, []).append(song_b)

    for song_a in only_a:
        norm_a = normalize_title(song_a.title)
        if not norm_a:
            continue
        pool = by_prefix.get(norm_a[:2], [])
        for song_b in pool:
            norm_b = normalize_title(song_b.title)
            exact_title = norm_a == norm_b
            score = (
                1.0
                if (
                    exact_title
                    and normalize_lyrics(song_a.songtext) == normalize_lyrics(song_b.songtext)
                )
                else compute_song_similarity(song_a, song_b)
            )
            if exact_title or score >= threshold:
                reason = "shodný normalizovaný název" if exact_title else "podobný název a text"
                candidates.append(
                    DuplicateCandidate(song_a=song_a, song_b=song_b, score=score, reason=reason)
                )

    candidates.sort(key=lambda c: c.score, reverse=True)
    return candidates
