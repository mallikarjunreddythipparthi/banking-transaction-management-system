"""Custom exceptions for the Banking & Transaction Management System."""


class BankingError(Exception):
    """Base exception for banking domain and validation errors."""


class ValidationError(BankingError):
    """Raised when user input or data fails validation rules."""


class DuplicateRecordError(BankingError):
    """Raised when a unique constraint (email, mobile, ID, or one account) is violated."""


class RecordNotFoundError(BankingError):
    """Raised when a requested customer or account record does not exist."""


class AccountClosedError(BankingError):
    """Raised when an operation is attempted on a closed account."""


class InsufficientFundsError(BankingError):
    """Raised when a withdrawal exceeds the available account balance."""


class AccountClosureError(BankingError):
    """Raised when an account cannot be closed (e.g., non-zero balance)."""


class IdentifierExhaustedError(BankingError):
    """Raised when the maximum allowed ID range for an entity is exhausted."""


class DataIntegrityError(BankingError):
    """Raised when stored JSON data is missing, malformed, or inconsistent."""


class StorageError(BankingError):
    """Raised when reading from or writing to JSON storage fails."""


class AuthenticationError(BankingError):
    """Raised for authentication setup or verification failures."""
