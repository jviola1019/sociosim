"""Amounts are whole minor units (cents, yen, fils) beside a currency code."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation

#: Currency code -> decimals: the euro, the 29 currencies the European Central
#: Bank publishes, and five that have three decimals.
CURRENCIES: dict[str, int] = {
    **dict.fromkeys((
        "USD", "EUR", "GBP", "AUD", "BRL", "CAD", "CHF", "CNY", "CZK", "DKK", "HKD", "HUF",
        "IDR", "ILS", "INR", "MXN", "MYR", "NOK", "NZD", "PHP", "PLN", "RON", "SEK", "SGD",
        "THB", "TRY", "ZAR"), 2),
    **dict.fromkeys(("JPY", "KRW", "ISK"), 0),
    **dict.fromkeys(("KWD", "BHD", "JOD", "OMR", "TND"), 3),
}


def _decimals(currency: str) -> int:
    if currency not in CURRENCIES:
        raise ValueError(f"{currency} is not a supported currency")
    return CURRENCIES[currency]


def to_minor(amount: str, currency: str) -> int:
    """ "1200.50", "USD" -> 120050. Never rounds: too many decimals is an error."""
    decimals = _decimals(currency)
    try:
        minor = Decimal(amount).scaleb(decimals)
    except InvalidOperation:
        minor = Decimal("NaN")
    if not minor.is_finite():
        raise ValueError(f"{amount!r} is not an amount")
    if minor != minor.to_integral_value():
        raise ValueError(f"{currency} has {decimals or 'no'} decimals")
    return int(minor)


def to_major(minor: int, currency: str) -> Decimal:
    return Decimal(minor).scaleb(-_decimals(currency))
