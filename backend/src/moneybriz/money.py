"""Convert between typed amounts and whole cents. No floating point."""

import re

MAX_CENTS = 99_999_999_999_999  # 999.999.999.999,99

EXAMPLE = "150.000,50"

# Plain digits, or groups of three separated by dots. The first group can't start with 0,
# so "0.500" is rejected instead of silently becoming 500.
AMOUNT = re.compile(r"(-?)([0-9]+|[1-9][0-9]{0,2}(?:\.[0-9]{3})+)(?:,([0-9]+))?")


def parse_amount(text: str) -> int:
    """Return the cents for an amount such as 150.000,50, or raise ValueError with a message."""
    text = text.strip()
    match = AMOUNT.fullmatch(text)
    if match is None:
        if re.fullmatch(r"-?[0-9][0-9.,]*[0-9]", text) and "." in text:
            raise ValueError(
                f"Use a dot for thousands and a comma for decimals, such as {EXAMPLE}."
            )
        raise ValueError(f"Enter an amount such as {EXAMPLE}.")

    sign, whole, decimals = match.groups(default="")
    if len(decimals) > 2:
        raise ValueError("Use at most 2 decimals.")

    digits = (whole.replace(".", "") + decimals.ljust(2, "0")).lstrip("0")
    if len(digits) > len(str(MAX_CENTS)):
        raise ValueError("The amount is too large.")

    cents = int(digits or "0")
    return -cents if sign else cents


def format_amount(cents: int) -> str:
    """Show cents as 150.000,50. No sign: it depends on the account type."""
    whole, decimals = divmod(abs(cents), 100)
    return f"{whole:,}".replace(",", ".") + f",{decimals:02}"


def typed_amount(cents: int) -> str:
    """Show cents as the user would type them. parse_amount reads the result back."""
    return f"-{format_amount(cents)}" if cents < 0 else format_amount(cents)
