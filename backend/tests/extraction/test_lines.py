from app.extraction.lines import to_lines
from app.extraction.types import Word


def word(text: str, x: float, y: float, height: float = 0.02, page: int = 1) -> Word:
    return Word(0, page, text, x, y, x + 0.1, y + height)


def texts(words: list[Word]) -> list[list[str]]:
    return [[word.text for word in line] for line in to_lines(words)]


def test_words_are_put_back_in_reading_order() -> None:
    words = [word("1481.40", 0.7, 0.5), word("Date", 0.1, 0.2), word("Total", 0.1, 0.5)]

    assert texts(words) == [["Date"], ["Total", "1481.40"]]


def test_two_columns_share_their_lines() -> None:
    words = [
        word("Seller", 0.1, 0.1),
        word("Dupont", 0.1, 0.13),
        word("Buyer", 0.6, 0.1),
        word("Martin", 0.6, 0.13),
    ]

    assert texts(words) == [["Seller", "Buyer"], ["Dupont", "Martin"]]


def test_words_that_are_not_perfectly_level_stay_together() -> None:
    assert texts([word("Total", 0.1, 0.505), word("12.00", 0.7, 0.5)]) == [["Total", "12.00"]]


def test_a_big_title_does_not_swallow_the_lines_beside_it() -> None:
    words = [
        word("INVOICE", 0.6, 0.1, height=0.08),
        word("Dupont", 0.1, 0.1),
        word("SARL", 0.3, 0.1),
        word("12 rue", 0.1, 0.133),
        word("Lyon", 0.3, 0.131),
        word("Paris", 0.1, 0.16),
    ]

    lines = texts(words)

    assert ["Dupont", "SARL"] in lines
    assert ["Paris"] in lines


def test_the_same_height_on_another_page_is_another_line() -> None:
    assert texts([word("b", 0.1, 0.5, page=2), word("a", 0.5, 0.5)]) == [["a"], ["b"]]


def test_no_words_give_no_lines() -> None:
    assert to_lines([]) == []
