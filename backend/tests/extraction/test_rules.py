import pytest

from app.extraction.rules import suggest_by_rules
from app.extraction.types import FieldName, Method, Word
from tests.extraction.page import page

FRENCH = """
    Atelier Dupont SARL                      FACTURE
    12 rue des Lilas                         N° de facture : FAC-2024-001
    69003 Lyon                               Date de facture : 22 mai 2024
    N° TVA : FR12345678901                   Date limite de paiement : 21/06/2024

    Facturé à
    Martin et Fils SAS

    Désignation            Qté     Prix HT        Total HT
    Peinture                 2      500,00 €    1 000,00 €
    Vernis                   1      234,50 €      234,50 €

                                   Total HT     1 234,50 €
                                   TVA 20 %       246,90 €
                                   Total TTC    1 481,40 €
"""

ENGLISH = """
    INVOICE                                  Kalahari Supplies (Pty) Ltd
    Invoice No: RF-95917                     679 Main Street
    Date: 11 July 2026                       VAT Reg No: 4982971099
    Due Date: 25 July 2026

    BILL TO
    Erongo Engineering Ltd

    Description            Qty    Unit Price      Amount
    Cable ties             500          0.12       60.00
    Import VAT paid          1        438.00      438.00

                                  Subtotal     £  498.00
                                  VAT 15%      £   74.70
                                  Total        £  572.70
                                  Amount due   £  500.00
"""


def suggest(words: list[Word]) -> dict[FieldName, str]:
    return {suggestion.field: suggestion.value for suggestion in suggest_by_rules(words)}


def test_a_french_invoice() -> None:
    assert suggest(page(FRENCH)) == {
        FieldName.SELLER: "Atelier Dupont SARL",
        FieldName.NUMBER: "FAC-2024-001",
        FieldName.ISSUE_DATE: "2024-05-22",
        FieldName.CURRENCY: "EUR",
        FieldName.NET: "1234.50",
        FieldName.TAX: "246.90",
        FieldName.TOTAL: "1481.40",
    }


def test_an_english_invoice() -> None:
    assert suggest(page(ENGLISH)) == {
        FieldName.SELLER: "Kalahari Supplies (Pty) Ltd",
        FieldName.NUMBER: "RF-95917",
        FieldName.ISSUE_DATE: "2026-07-11",
        FieldName.CURRENCY: "GBP",
        FieldName.NET: "498.00",
        FieldName.TAX: "74.70",
        FieldName.TOTAL: "572.70",
    }


def test_the_proof_is_the_value_and_not_its_label() -> None:
    words = page(FRENCH)
    text = {word.id: word.text for word in words}

    proof = {
        suggestion.field: [text[word_id] for word_id in suggestion.word_ids]
        for suggestion in suggest_by_rules(words)
    }

    assert proof == {
        FieldName.SELLER: ["Atelier", "Dupont", "SARL"],
        FieldName.NUMBER: ["FAC-2024-001"],
        FieldName.ISSUE_DATE: ["22", "mai", "2024"],
        FieldName.CURRENCY: ["€"],
        FieldName.NET: ["1 234,50"],
        FieldName.TAX: ["246,90"],
        FieldName.TOTAL: ["1 481,40"],
    }
    assert all(suggestion.method is Method.RULES for suggestion in suggest_by_rules(words))


@pytest.mark.parametrize(
    ("text", "tax", "words"),
    [
        ("TVA 20 %    100,00 €\nTVA 10 %     50,00 €", "150.00", 2),
        ("TVA 20 % (base 500,00 €)    100,00 €", "100.00", 1),
        ("TVA 20 %    100,00\nTVA 10 %     50,00\nTotal TVA   150,00", "150.00", 1),
        ("TVA 20 %    100,00 €\n\nTVA 20 %    100,00 €", "100.00", 1),  # printed twice
        ("GST     5.00\nPST     7.00", "12.00", 2),
        ("TVA 0 %    0,00 €", "0.00", 1),
    ],
)
def test_tax_lines(text: str, tax: str, words: int) -> None:
    [suggestion] = [s for s in suggest_by_rules(page(text)) if s.field is FieldName.TAX]

    assert suggestion.value == tax
    assert len(suggestion.word_ids) == words


@pytest.mark.parametrize(
    "text",
    [
        "Total",
        "Total      see page 2",
        "TVA non applicable, art. 293 B du CGI",
        "TVA 20 %",
        "Due Date: 25/07/2026",
        "Échéance : 25/07/2026",
        "Supplier Inv No: SI895242",
        "VAT Reg No: 4982971099",
        "Invoice No:",
        "Withholding tax 15%     2,284.37",
        "",
    ],
)
def test_nothing_is_better_than_a_guess(text: str) -> None:
    assert suggest(page(text)) == {}


@pytest.mark.parametrize(
    ("text", "field", "value"),
    [
        (
            "Invoice Number     Invoice Date\nF-12               22/05/2024",
            FieldName.NUMBER,
            "F-12",
        ),
        (
            "Invoice Number     Invoice Date\nF-12               22/05/2024",
            FieldName.ISSUE_DATE,
            "2024-05-22",
        ),
        (
            "Total HT      TVA        Total TTC\n100,00       20,00      120,00",
            FieldName.TAX,
            "20.00",
        ),
        (
            "Total HT      TVA        Total TTC\n100,00       20,00      120,00",
            FieldName.TOTAL,
            "120.00",
        ),
    ],
)
def test_a_value_can_be_under_its_label(text: str, field: FieldName, value: str) -> None:
    assert suggest(page(text))[field] == value


@pytest.mark.parametrize(
    ("text", "number"),
    [
        ("Facture n°FA-2023-16", "FA-2023-16"),
        ("Numéro N°8667", "N°8667"),
        ("Facture numéro : 2025/0133", "2025/0133"),
        ("FACTURE\nn° FA250605", "FA250605"),
        ("Invoice #: BW-7", "BW-7"),
        ("Invoice #BW-7", "BW-7"),
        ("Invoice BW-7", "BW-7"),
        ("Facture du 22/05/2024", None),
    ],
)
def test_ways_to_write_the_number(text: str, number: str | None) -> None:
    assert suggest(page(text)).get(FieldName.NUMBER) == number


@pytest.mark.parametrize(
    ("text", "day"),
    [
        ("Date: 03/04/2024\nTotal   $5.00", "2024-03-04"),  # American
        ("Date: 03/04/2024\nTotal   £5.00", "2024-04-03"),
        ("Date:03/04/2024", "2024-04-03"),
        ("Date: 11 July 2026 at 10:00", "2026-07-11"),
    ],
)
def test_ways_to_write_the_date(text: str, day: str) -> None:
    assert suggest(page(text))[FieldName.ISSUE_DATE] == day


@pytest.mark.parametrize(
    ("text", "total", "currency"),
    [
        ("Total   -€ 50.00", "-50.00", "EUR"),
        ("Total   (50.00) EUR", "-50.00", "EUR"),
        ("Total   R 26 407,31", "26407.31", "ZAR"),
        ("Total   1 234,500 DT", "1234.500", "TND"),
        ("Total   500 €", "500", "EUR"),
        ("Total   EUR 10.00\nTotal invoice amount payable   N$ 199.87", "199.87", "NAD"),
        ("Currency: USD\nTotal   10.00", "10.00", "USD"),
    ],
)
def test_totals_and_their_currency(text: str, total: str, currency: str) -> None:
    found = suggest(page(text))

    assert found[FieldName.TOTAL] == total
    assert found[FieldName.CURRENCY] == currency


def test_the_customer_is_never_the_seller() -> None:
    text = """
        Greenleaf Office Supply

        BILL TO
        Coastal Restaurants Inc
    """

    assert FieldName.SELLER not in suggest(page(text))


@pytest.mark.parametrize(
    ("line", "seller"),
    [
        ("Éditions Lunaire SAS - 73 avenue de la Gare", "Éditions Lunaire SAS"),
        ("Dupont - Martin SAS", "Dupont - Martin SAS"),
        ("Erongo Tyre & Parts (Pty) Ltd", "Erongo Tyre & Parts (Pty) Ltd"),
    ],
)
def test_the_address_is_not_part_of_the_name(line: str, seller: str) -> None:
    assert suggest(page(line)) == {FieldName.SELLER: seller}


def test_a_company_at_the_bottom_is_not_the_seller() -> None:
    assert suggest(page("Hello" + "\n" * 14 + "Dupont SA")) == {}


def test_the_total_on_the_last_page_wins() -> None:
    first = page("Total   10.00")
    second = page("Total   30.00", number=2, first_id=len(first))

    assert suggest(first + second)[FieldName.TOTAL] == "30.00"
