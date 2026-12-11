"""Payment orchestration and external notification service layer."""

import os
import requests
from campuspay.exceptions import (
    InsufficientFundsError,
    MissingApiKeyError,
    NotificationFailedError,
)
from campuspay.repository import WalletRepository
from campuspay.wallet import calculate_discount


class PaymentService:
    """Service orchestrating payments, discount application, and third-party notifications."""

    DEFAULT_NOTIFICATION_URL = "https://api.campuspay-notifications.internal/v1/notify"

    def __init__(self, repo: WalletRepository, notification_url: str = DEFAULT_NOTIFICATION_URL) -> None:
        self.repo = repo
        self.notification_url = notification_url

    def send_payment_notification(self, student_id: str, amount_cents: int, message: str) -> bool:
        """Sends an outbound notification via external HTTP API.

        Requirements:
            1. Reads the API key from environment variable: os.getenv("CAMPUSPAY_API_KEY").
               If missing or empty, raises MissingApiKeyError("CAMPUSPAY_API_KEY not configured").
            2. Sends an HTTP POST request to self.notification_url using requests.post:
               - headers: {"Authorization": f"Bearer {api_key}"}
               - json payload: {"student_id": student_id, "amount_cents": amount_cents, "message": message}
               - timeout: 5.0 seconds
            3. If requests raises any requests.exceptions.RequestException (e.g. ConnectionError, Timeout),
               catch it and raise NotificationFailedError("Failed to reach notification gateway") from err.
            4. If response.status_code != 200, raise NotificationFailedError(f"HTTP error: {response.status_code}").
            5. Returns True on success.
        """
        api_key = os.getenv("CAMPUSPAY_API_KEY")
        if not api_key:
            raise MissingApiKeyError("CAMPUSPAY_API_KEY not configured")

        try:
            response = requests.post(
                self.notification_url,
                headers={"Authorization": f"Bearer {api_key}"},
                json={
                    "student_id": student_id,
                    "amount_cents": amount_cents,
                    "message": message,
                },
                timeout=5.0,
            )
        except requests.exceptions.RequestException as err:
            raise NotificationFailedError(
                f"Failed to reach notification gateway: {err}"
            ) from err

        if response.status_code != 200:
            raise NotificationFailedError(f"HTTP error: {response.status_code}")
        return True

    def pay_with_discount(self, student_id: str, amount_cents: int, item_name: str) -> int:
        """Applies student discount, deducts balance, and triggers notification.

        Args:
            student_id: The student making the purchase.
            amount_cents: Original price of item before discount.
            item_name: Description of the item.

        Returns:
            The final price in cents actually charged to the wallet.

        Raises:
            InsufficientFundsError: If wallet balance is less than final charged price.
        """
        wallet = self.repo.get_wallet(student_id)
        discount = calculate_discount(amount_cents, wallet.profile)
        final_price = amount_cents - discount

        if wallet.balance_cents < final_price:
            raise InsufficientFundsError(
                f"{student_id} has {wallet.balance_cents} cents, needs {final_price}"
            )

        wallet.balance_cents -= final_price
        self.send_payment_notification(
            student_id, final_price, f"Payment for {item_name}"
        )
        return final_price
