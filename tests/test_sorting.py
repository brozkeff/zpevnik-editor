"""Unit testy pro české abecední řazení (collation) a stav záhlaví sloupců."""

from __future__ import annotations

from zpevnik_editor.sorting import (
    _fallback_cs_key,
    cycle_sort_state,
    czech_sort_key,
    sort_heading_text,
)


def test_czech_collation_order() -> None:
    words = [
        "žába",
        "Zebra",
        "Škola",
        "sova",
        "řeka",
        "růže",
        "chata",
        "hroch",
        "dům",
        "čáp",
        "cirkus",
        "áb",
        "ab",
    ]
    expected = [
        "ab",
        "áb",
        "cirkus",
        "čáp",
        "dům",
        "hroch",
        "chata",
        "růže",
        "řeka",
        "sova",
        "Škola",
        "Zebra",
        "žába",
    ]
    assert sorted(words, key=czech_sort_key) == expected


def test_fallback_cs_key_order() -> None:
    words = ["chata", "hroch", "cirkus", "čáp", "řeka", "růže", "žába", "zebra", "škola", "sova"]
    expected = ["cirkus", "čáp", "hroch", "chata", "růže", "řeka", "sova", "škola", "zebra", "žába"]
    assert sorted(words, key=_fallback_cs_key) == expected


def test_cycle_sort_state_toggles_direction() -> None:
    assert cycle_sort_state(None, False, "title") == ("title", False)
    assert cycle_sort_state("title", False, "title") == ("title", True)
    assert cycle_sort_state("title", True, "title") == ("title", False)
    assert cycle_sort_state("title", True, "author") == ("author", False)


def test_sort_heading_text() -> None:
    assert sort_heading_text("Název", "title", None, False) == "Název"
    assert sort_heading_text("Název", "title", "title", False) == "Název ▲"
    assert sort_heading_text("Název", "title", "title", True) == "Název ▼"
    assert sort_heading_text("Autor", "author", "title", True) == "Autor"
