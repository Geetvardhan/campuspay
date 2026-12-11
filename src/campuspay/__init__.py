"""CampusPay package entrypoint."""

from campuspay.exceptions import (
    AccountNotFoundError,
    CampusPayError,
    DuplicateAccountError,
    InsufficientFundsError,
    InvalidProfileError,
    MissingApiKeyError,
    NegativeBalanceError,
    NotificationFailedError,
)
from campuspay.repository import WalletRepository
from campuspay.service import PaymentService
from campuspay.wallet import Wallet, calculate_discount

__all__ = [
    "AccountNotFoundError",
    "CampusPayError",
    "DuplicateAccountError",
    "InsufficientFundsError",
    "InvalidProfileError",
    "MissingApiKeyError",
    "NegativeBalanceError",
    "NotificationFailedError",
    "PaymentService",
    "Wallet",
    "WalletRepository",
    "calculate_discount",
]
