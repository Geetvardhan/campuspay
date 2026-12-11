"""In-memory wallet repository with atomic transfer operations."""

from typing import Dict
from campuspay.exceptions import (
    AccountNotFoundError,
    DuplicateAccountError,
    InsufficientFundsError,
)
from campuspay.wallet import Wallet


class WalletRepository:
    """In-memory repository managing student wallet persistence and atomic transactions."""

    def __init__(self) -> None:
        self._wallets: Dict[str, Wallet] = {}

    def add_wallet(self, wallet: Wallet) -> None:
        """Stores a new wallet.

        Raises:
            DuplicateAccountError: If student_id already exists.
        """
        if wallet.student_id in self._wallets:
            raise DuplicateAccountError(f"Account already exists: {wallet.student_id}")
        self._wallets[wallet.student_id] = wallet

    def get_wallet(self, student_id: str) -> Wallet:
        """Retrieves a wallet by student_id.

        Raises:
            AccountNotFoundError: If student_id is not registered.
        """
        try:
            return self._wallets[student_id]
        except KeyError:
            raise AccountNotFoundError(f"Account not found: {student_id}") from None

    def clear(self) -> None:
        """Removes all wallets (useful for test teardown)."""
        self._wallets.clear()

    def count(self) -> int:
        """Returns the total number of registered accounts."""
        return len(self._wallets)

    def transfer(self, from_id: str, to_id: str, amount_cents: int) -> None:
        """Transfers amount_cents from from_id to to_id atomically.

        Business & Safety Rules:
            1. amount_cents must be strictly positive (> 0), otherwise raise ValueError.
            2. from_id cannot be identical to to_id, otherwise raise ValueError.
            3. Both accounts must exist, otherwise raise AccountNotFoundError.
            4. Sender must have balance_cents >= amount_cents, otherwise raise InsufficientFundsError.
            5. ATOMICITY GUARANTEE: If sender has insufficient funds, NO funds may be deducted
               from either account (state must remain completely unchanged).

        Args:
            from_id: Sender student ID.
            to_id: Receiver student ID.
            amount_cents: Amount to transfer in euro cents.
        """
        if amount_cents <= 0:
            raise ValueError("Transfer amount must be positive")
        if from_id == to_id:
            raise ValueError("Cannot transfer to the same account")

        # Validate everything BEFORE touching any balance: this is what makes
        # the operation atomic (all checks pass, or nothing changes).
        sender = self.get_wallet(from_id)
        receiver = self.get_wallet(to_id)
        if sender.balance_cents < amount_cents:
            raise InsufficientFundsError(
                f"{from_id} has {sender.balance_cents} cents, needs {amount_cents}"
            )

        sender.balance_cents -= amount_cents
        receiver.balance_cents += amount_cents
