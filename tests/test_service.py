"""Cycle 3: Tests for PaymentService, monkeypatching, and external isolation.

Lead Test Engineer: Student C
Lead Implementation Engineer: Student A

Workflow (TDD Ping-Pong):
1. Student C writes failing tests (RED) using PyTest's built-in `monkeypatch` fixture.
2. Git commit: `test(cycle3): add mocked notification and integration payment tests`
3. Student A pulls changes and writes code in `src/campuspay/service.py` to make them pass (GREEN).
4. Git commit: `feat(cycle3): implement PaymentService with resilient error handling`
"""

import pytest
import requests
from campuspay.exceptions import (
    InsufficientFundsError,
    MissingApiKeyError,
    NotificationFailedError,
)
from campuspay.service import PaymentService


# A dummy HTTP response class to simulate requests.post responses in unit tests
class DummyResponse:
    def __init__(self, status_code: int = 200, json_data: dict = None):
        self.status_code = status_code
        self._json_data = json_data or {"status": "ok"}

    def json(self):
        return self._json_data


def _forbid_network(*args, **kwargs):
    """Stand-in for requests.post that fails the test if any HTTP call is attempted."""
    raise AssertionError("requests.post must not be called in this test")


# ==============================================================================
# Task 3.1: Environment Variable Mocking with monkeypatch.setenv (Student C)
# ==============================================================================

def test_notification_missing_api_key_raises(monkeypatch, empty_repo):
    """Verify that MissingApiKeyError is raised when CAMPUSPAY_API_KEY is not set."""
    monkeypatch.delenv("CAMPUSPAY_API_KEY", raising=False)
    monkeypatch.setattr(requests, "post", _forbid_network)
    service = PaymentService(empty_repo)

    with pytest.raises(MissingApiKeyError):
        service.send_payment_notification("alice.epita", 1000, "Coffee")


def test_notification_empty_api_key_raises(monkeypatch, empty_repo):
    """Verify that an empty CAMPUSPAY_API_KEY is treated as missing."""
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "")
    monkeypatch.setattr(requests, "post", _forbid_network)
    service = PaymentService(empty_repo)

    with pytest.raises(MissingApiKeyError):
        service.send_payment_notification("alice.epita", 1000, "Coffee")


# ==============================================================================
# Task 3.2: HTTP Network Mocking with monkeypatch.setattr (Student C)
# ==============================================================================

def test_notification_success_mocked(monkeypatch, empty_repo):
    """Verify successful notification delivery when requests.post returns HTTP 200.

    CRITICAL RULE: This test MUST NEVER reach out to the real Internet!
    """
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_secret_key_123")
    calls = []

    def fake_post(url, headers, json, timeout):
        calls.append(url)
        assert "Bearer test_secret_key_123" in headers.get("Authorization", "")
        assert json == {
            "student_id": "alice.epita",
            "amount_cents": 1500,
            "message": "Cafeteria lunch",
        }
        assert timeout == 5.0
        return DummyResponse(status_code=200)

    monkeypatch.setattr(requests, "post", fake_post)
    service = PaymentService(empty_repo)

    result = service.send_payment_notification("alice.epita", 1500, "Cafeteria lunch")

    assert result is True
    assert calls == [PaymentService.DEFAULT_NOTIFICATION_URL]


def test_notification_uses_custom_url(monkeypatch, empty_repo):
    """Verify the service posts to the notification_url given at construction."""
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_key")
    seen = {}

    def fake_post(url, headers, json, timeout):
        seen["url"] = url
        return DummyResponse(status_code=200)

    monkeypatch.setattr(requests, "post", fake_post)
    service = PaymentService(empty_repo, notification_url="https://mock.local/notify")

    assert service.send_payment_notification("bob.epita", 100, "Snack") is True
    assert seen["url"] == "https://mock.local/notify"


def test_notification_network_failure_handled(monkeypatch, empty_repo):
    """Verify that network outages (ConnectionError) raise NotificationFailedError cleanly."""
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_key")

    def fake_failing_post(url, headers, json, timeout):
        raise requests.exceptions.ConnectionError("DNS failure: host unreachable")

    monkeypatch.setattr(requests, "post", fake_failing_post)
    service = PaymentService(empty_repo)

    with pytest.raises(NotificationFailedError, match="Failed to reach notification gateway") as exc_info:
        service.send_payment_notification("alice.epita", 1500, "Cafeteria lunch")

    # The original network error is chained, and its detail is kept in the message
    assert "unreachable" in str(exc_info.value)
    assert isinstance(exc_info.value.__cause__, requests.exceptions.ConnectionError)


def test_notification_timeout_handled(monkeypatch, empty_repo):
    """Verify that any RequestException (here a Timeout) is also converted."""
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_key")

    def fake_timeout_post(url, headers, json, timeout):
        raise requests.exceptions.Timeout("Read timed out")

    monkeypatch.setattr(requests, "post", fake_timeout_post)
    service = PaymentService(empty_repo)

    with pytest.raises(NotificationFailedError, match="Failed to reach notification gateway"):
        service.send_payment_notification("alice.epita", 1500, "Cafeteria lunch")


@pytest.mark.parametrize("status_code", [500, 404, 201])
def test_notification_non_200_raises(monkeypatch, empty_repo, status_code):
    """Verify that any response other than HTTP 200 raises NotificationFailedError."""
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_key")
    monkeypatch.setattr(requests, "post", lambda *a, **k: DummyResponse(status_code=status_code))
    service = PaymentService(empty_repo)

    with pytest.raises(NotificationFailedError, match=str(status_code)):
        service.send_payment_notification("alice.epita", 500, "Coffee")


# ==============================================================================
# Task 3.3: End-to-End Orchestration: pay_with_discount (Student C)
# ==============================================================================

def test_pay_with_discount_success(monkeypatch, funded_repo):
    """Verify that Alice ('boursier') buys a 10.00€ book, receives 20% discount,

    is charged 8.00€ (800 cents), and notification is triggered!
    """
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_key")
    sent = []

    def fake_post(url, headers, json, timeout):
        sent.append(json)
        return DummyResponse(status_code=200)

    monkeypatch.setattr(requests, "post", fake_post)
    service = PaymentService(funded_repo)

    charged = service.pay_with_discount("alice.epita", 1000, "Algorithms Book")

    assert charged == 800
    assert funded_repo.get_wallet("alice.epita").balance_cents == 4200
    assert len(sent) == 1
    assert sent[0]["student_id"] == "alice.epita"
    assert sent[0]["amount_cents"] == 800
    assert "Algorithms Book" in sent[0]["message"]


def test_pay_standard_profile_pays_full_price(monkeypatch, funded_repo):
    """Verify that Bob ('standard') gets no discount and is charged the full price."""
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_key")
    monkeypatch.setattr(requests, "post", lambda *a, **k: DummyResponse(status_code=200))
    service = PaymentService(funded_repo)

    charged = service.pay_with_discount("bob.epita", 1500, "Lunch")

    assert charged == 1500
    assert funded_repo.get_wallet("bob.epita").balance_cents == 500


def test_pay_with_discount_insufficient_funds_raises(monkeypatch, funded_repo):
    """Verify that Bob (2000 cents) attempting to buy a 50.00€ item raises InsufficientFundsError."""
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_key")
    monkeypatch.setattr(requests, "post", _forbid_network)  # no notification on failure
    service = PaymentService(funded_repo)

    with pytest.raises(InsufficientFundsError):
        service.pay_with_discount("bob.epita", 5000, "Computer monitor")

    assert funded_repo.get_wallet("bob.epita").balance_cents == 2000
