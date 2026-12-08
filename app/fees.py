# def calculate_fee(amount):
#     fee = amount * 0.3
#     if fee < 2:
#         fee == 2
#     return round(fee)

from decimal import Decimal, ROUND_HALF_UP

FEE_RATE = Decimal("0.03")
MIN_FEE = Decimal("2.00")
CENT = Decimal("0.01")

def calculate_fee(amount) -> Decimal:
    """Fee is 3% of the amount, rounded to cents (half-up), never below USD 2.00."""
    if isinstance(amount, float):
        amount = Decimal(str(amount))  # str() avoids binary float noise
    amount = Decimal(amount)
    if not amount.is_finite() or amount <= 0:
        raise ValueError("amount must be a positive number")
    fee = (amount * FEE_RATE).quantize(CENT, rounding=ROUND_HALF_UP)
    return max(fee, MIN_FEE)
