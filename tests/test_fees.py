from decimal import Decimal
import pytest
from app.fees import calculate_fee

@pytest.mark.parametrize(
    "amount, expected",
    [
        ("10.00", "2.00"),
        ("50.00", "2.00"),
        ("66.67", "2.00"),
        ("100.00", "3.00"),
        ("1000.00", "30.00"),
    ],
)

def test_cases_from_the_brief(amount, expected):
    assert calculate_fee(Decimal(amount)) == Decimal(expected)


def test_keeps_cents_not_whole_dollars():
    # 3% of 150 = 4.50. A function that rounds to whole dollars cannot pass this.
    assert calculate_fee(Decimal("150.00")) == Decimal("4.50")


def test_rounds_half_up_to_cents():
    assert calculate_fee(Decimal("68.50")) == Decimal("2.06")    # 2.055 -> 2.06
    assert calculate_fee(Decimal("100.17")) == Decimal("3.01")   # 3.0051 -> 3.01


def test_minimum_fee_applies_below_the_threshold():
    assert calculate_fee(Decimal("66.00")) == Decimal("2.00")    # 3% = 1.98 -> minimum


def test_float_input_is_handled():
    assert calculate_fee(66.67) == Decimal("2.00")
    assert calculate_fee(100.0) == Decimal("3.00")


@pytest.mark.parametrize("bad", [0, -5, Decimal("NaN"), Decimal("Infinity")])
def test_rejects_invalid_amounts(bad):
    with pytest.raises(ValueError):
        calculate_fee(bad)