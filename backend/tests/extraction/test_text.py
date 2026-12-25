import pytest

from app.extraction.text import normalize_text


@pytest.mark.parametrize(
    ("printed", "read"),
    [
        ("Société Générale", "SOCIETE GENERALE"),
        ("Cœur de Lyon S.A.R.L.", "COEUR DE LYON SARL"),
        ("L’Oréal", "L'OREAL"),
        ("Électricité\u00a0de France", "Electricite  de\nFrance"),
        ("e\u0301cole", "école"),  # the same letter, stored as "e" plus an accent
        ("Facture N° 12", "facture no 12"),
        ("Dupont-Martin,", "Dupont Martin"),
    ],
)
def test_the_same_name_written_differently_matches(printed: str, read: str) -> None:
    assert normalize_text(printed) == normalize_text(read)


def test_the_result_is_plain_lowercase_words() -> None:
    assert normalize_text("  Société   Générale, S.A. ") == "societe generale sa"


@pytest.mark.parametrize(
    ("one", "other"), [("FAC-2024-001", "FAC-2024-007"), ("Dupont", "Dupond"), ("12.50", "1250")]
)
def test_different_values_stay_different(one: str, other: str) -> None:
    assert normalize_text(one) != normalize_text(other)


@pytest.mark.parametrize("text", ["", "  ", "--"])
def test_text_without_words_is_empty(text: str) -> None:
    assert normalize_text(text) == ""
