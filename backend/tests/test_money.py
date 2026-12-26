import pytest

from moneybriz.money import MAX_CENTS, format_amount, parse_amount

DOTS_AND_COMMAS = "Use a dot for thousands and a comma for decimals, such as 150.000,50."
UNREADABLE = "Enter an amount such as 150.000,50."


@pytest.mark.parametrize(
    ("text", "cents"),
    [
        ("0", 0),
        ("-0", 0),
        ("5,5", 550),
        ("0,05", 5),
        ("150000,50", 15000050),
        ("150.000,50", 15000050),
        ("1.234", 123400),
        ("-1.234.567,89", -123456789),
        ("  200  ", 20000),
        ("999.999.999.999,99", MAX_CENTS),
        ("-999.999.999.999,99", -MAX_CENTS),
    ],
)
def test_reads_accounting_format(text: str, cents: int):
    assert parse_amount(text) == cents


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("1.23", DOTS_AND_COMMAS),
        ("-500.25", DOTS_AND_COMMAS),
        ("1.23,00", DOTS_AND_COMMAS),
        ("15.0000", DOTS_AND_COMMAS),
        ("1234.567", DOTS_AND_COMMAS),
        ("150,000.50", DOTS_AND_COMMAS),
        # Reads like a decimal, so it must not silently become 500.
        ("0.500", DOTS_AND_COMMAS),
        ("10,505", "Use at most 2 decimals."),
        ("1.000.000.000.000", "The amount is too large."),
        ("9" * 5000, "The amount is too large."),
        ("$ 100", UNREADABLE),
        ("+5", UNREADABLE),
        ("1 000", UNREADABLE),
        (",50", UNREADABLE),
        ("5,", UNREADABLE),
        ("-", UNREADABLE),
        ("abc", UNREADABLE),
        ("1e5", UNREADABLE),
        ("٣", UNREADABLE),
    ],
)
def test_rejects_other_formats(text: str, message: str):
    with pytest.raises(ValueError) as error:
        parse_amount(text)
    assert str(error.value) == message


@pytest.mark.parametrize(
    ("cents", "text"),
    [
        (0, "0,00"),
        (5, "0,05"),
        (15000050, "150.000,50"),
        (-50025, "500,25"),
        (MAX_CENTS, "999.999.999.999,99"),
    ],
)
def test_shows_accounting_format_without_a_sign(cents: int, text: str):
    assert format_amount(cents) == text


@pytest.mark.parametrize("cents", [0, 1, 99, 100, 99999, 100000, 123456789, MAX_CENTS])
def test_shown_amounts_can_be_typed_back(cents: int):
    assert parse_amount(format_amount(cents)) == cents
