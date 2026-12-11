"""Cycle 1: Tests for Wallet initialization, validation, and discount calculation.

Lead Test Engineer: Student A
Lead Implementation Engineer: Student B

Workflow (TDD Ping-Pong):
1. Student A writes failing tests (RED) in this file.
2. Git commit: `test(cycle1): add tests for wallet validation and parametrized discounts`
3. Student B pulls changes and writes minimal code in `src/campuspay/wallet.py` to make them pass (GREEN).
4. Git commit: `feat(cycle1): implement wallet validation and discount logic`
"""

import pytest
from campuspay.exceptions import InvalidProfileError, NegativeBalanceError
from campuspay.wallet import Wallet, calculate_discount


# ==============================================================================
# Task 1.1: Wallet Validation Tests (Student A)
# ==============================================================================

def test_wallet_creation_valid():
    """Verify that a valid wallet can be created with expected attributes."""
    wallet = Wallet(student_id="charlie.epita", balance_cents=1500, profile="standard")

    assert wallet.student_id == "charlie.epita"
    assert wallet.balance_cents == 1500
    assert wallet.profile == "standard"


def test_wallet_creation_default_profile_is_standard():
    """Verify that the profile defaults to 'standard' when omitted."""
    wallet = Wallet(student_id="dana.epita", balance_cents=0)

    assert wallet.profile == "standard"
    assert wallet.balance_cents == 0  # zero balance is a valid boundary


def test_wallet_creation_negative_balance_raises():
    """Verify that creating a wallet with negative balance raises NegativeBalanceError."""
    with pytest.raises(NegativeBalanceError):
        Wallet(student_id="bad.student", balance_cents=-500)


def test_wallet_creation_invalid_profile_raises():
    """Verify that creating a wallet with an unknown profile raises InvalidProfileError."""
    with pytest.raises(InvalidProfileError):
        Wallet(student_id="bad.profile", balance_cents=1000, profile="vip")


# ==============================================================================
# Task 1.2: Parametrized Discount Calculation Tests (Student A)
# ==============================================================================

@pytest.mark.parametrize(
    "amount_cents, profile, expected_discount",
    [
        (1000, "boursier", 200),  # 20% of 10.00€ is 2.00€
        (1555, "boursier", 311),  # rounding check: 1555 * 0.20 = 311.0
        (1000, "standard", 0),    # standard profile gets no discount
        (0, "boursier", 0),       # zero-amount boundary
        (0, "standard", 0),       # zero-amount boundary
    ],
)
def test_calculate_discount_valid(amount_cents: int, profile: str, expected_discount: int):
    """Test discount calculation across different profiles and amounts."""
    result = calculate_discount(amount_cents, profile)

    assert result == expected_discount
    assert isinstance(result, int)


def test_calculate_discount_negative_amount_raises():
    """Verify that a negative purchase amount raises ValueError."""
    with pytest.raises(ValueError, match="negative"):
        calculate_discount(-100, "standard")


def test_calculate_discount_invalid_profile_raises():
    """Verify that an unsupported profile raises InvalidProfileError."""
    with pytest.raises(InvalidProfileError):
        calculate_discount(1000, "alumni")
