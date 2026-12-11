"""CampusPay custom domain exceptions."""


class CampusPayError(Exception):
    """Base exception for all CampusPay domain errors."""
    pass


class NegativeBalanceError(CampusPayError):
    """Raised when an account is initialized with or reaches a forbidden negative balance."""
    pass


class InvalidProfileError(CampusPayError):
    """Raised when an unknown student profile discount type is provided."""
    pass


class InsufficientFundsError(CampusPayError):
    """Raised when a wallet lacks sufficient balance for a transfer or payment."""
    pass


class DuplicateAccountError(CampusPayError):
    """Raised when attempting to register a wallet with an existing student_id."""
    pass


class AccountNotFoundError(CampusPayError):
    """Raised when looking up an account that does not exist in the repository."""
    pass


class MissingApiKeyError(CampusPayError):
    """Raised when required environment variables (e.g. CAMPUSPAY_API_KEY) are missing."""
    pass


class NotificationFailedError(CampusPayError):
    """Raised when an external notification delivery fails due to network or gateway error."""
    pass
