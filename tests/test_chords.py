"""Unit a regresní testy pro detekci akordů v textu písně."""

from __future__ import annotations

from zpevnik_editor.chords import find_chord_spans, is_chord_token


def _extract_tokens(text: str) -> list[str]:
    return [text[start:end] for start, end in find_chord_spans(text)]


def test_inline_bracketed_chords() -> None:
    text = "[Emi]Pěnu s rychnó [Hmi]jablečnó,"
    assert _extract_tokens(text) == ["[Emi]", "[Hmi]"]


def test_standalone_bracketed_chord_line() -> None:
    text = "kapo III \n[Emi]      [H7]           [Emi] \nČasto se bráním smutnění, "
    assert _extract_tokens(text) == ["[Emi]", "[H7]", "[Emi]"]


def test_standalone_plain_chord_line() -> None:
    text = "Dmi                        A7\nRascvietali jablani i grušy"
    assert _extract_tokens(text) == ["Dmi", "A7"]


def test_plain_chord_line_with_bars_and_repeats() -> None:
    text = "| Ami | Dmi7 | G7 | Cmaj7 | (2x)\nNechci víc, jen zůstat stát"
    assert _extract_tokens(text) == ["Ami", "Dmi7", "G7", "Cmaj7"]


def test_non_chord_lines_and_markers_are_ignored() -> None:
    text = "[Ref] A já jsem doma\n[1.] Sloka\nkapo II"
    assert _extract_tokens(text) == []


def test_is_chord_token_variants() -> None:
    for chord in ("A", "Emi", "Hmi", "H7", "Dmi", "A7", "F#m7", "Bb", "G/B", "Cadd9", "Fis", "Es"):
        assert is_chord_token(chord), chord
    for non_chord in ("", "Ref", "kapo", "III", "1.", "Sloka", "Rascvietali", "Často"):
        assert not is_chord_token(non_chord), non_chord
