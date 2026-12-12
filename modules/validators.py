"""Shared constants and input/record validation helpers."""

import re
from datetime import datetime
from modules.exceptions import ValidationError

MAX_TRANSACTION_AMOUNT = 100000
MIN_TRANSACTION_AMOUNT = 1

ACCOUNT_TYPES = ("Savings", "Current")
ACCOUNT_STATUSES = ("ACTIVE", "CLOSED")
TRANSACTION_TYPES = ("DEPOSIT", "WITHDRAWAL")

TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S"

CUSTOMER_ID_PATTERN = re.compile(r"BANK[0-9]{5}")
ACCOUNT_NUMBER_PATTERN = re.compile(r"[0-9]{11}")
TRANSACTION_ID_PATTERN = re.compile(r"TXN[0-9]{5}")
NAME_PATTERN = re.compile(r"[A-Za-z ]+")
EMAIL_PATTERN = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
MOBILE_PATTERN = re.compile(r"[6-9][0-9]{9}")
DIGITS_ONLY_PATTERN = re.compile(r"[0-9]+")


def is_strict_int(value) -> bool:
    """Return True if value is an int and not a bool."""
    return isinstance(value, int) and not isinstance(value, bool)


def validate_customer_id(customer_id: str) -> str:
    """Validate and return a Customer ID matching BANK + 5 ASCII digits."""
    if not isinstance(customer_id, str):
        raise ValidationError("Customer ID must be a text string.")
    cleaned = customer_id.strip()
    if not CUSTOMER_ID_PATTERN.fullmatch(cleaned):
        raise ValidationError(
            "Invalid Customer ID format. Expected 'BANK' followed by 5 digits (e.g., BANK00001)."
        )
    return cleaned


def validate_account_number(account_number: str) -> str:
    """Validate and return an 11-digit ASCII Account Number."""
    if not isinstance(account_number, str):
        raise ValidationError("Account number must be a text string.")
    cleaned = account_number.strip()
    if not ACCOUNT_NUMBER_PATTERN.fullmatch(cleaned):
        raise ValidationError(
            "Invalid Account Number format. Expected exactly 11 digits (e.g., 10000000001)."
        )
    return cleaned


def validate_transaction_id(transaction_id: str) -> str:
    """Validate and return a Transaction ID matching TXN + 5 ASCII digits."""
    if not isinstance(transaction_id, str):
        raise ValidationError("Transaction ID must be a text string.")
    cleaned = transaction_id.strip()
    if not TRANSACTION_ID_PATTERN.fullmatch(cleaned):
        raise ValidationError(
            "Invalid Transaction ID format. Expected 'TXN' followed by 5 digits (e.g., TXN00001)."
        )
    return cleaned


def validate_name(name: str) -> str:
    """Validate and return a customer name (nonblank letters and spaces)."""
    if not isinstance(name, str):
        raise ValidationError("Name must be a text string.")
    cleaned = name.strip()
    if not cleaned or not NAME_PATTERN.fullmatch(cleaned):
        raise ValidationError(
            "Invalid name. Name must be non-empty and contain only letters and spaces."
        )
    return cleaned


def validate_email(email: str) -> str:
    """Validate and return a trimmed email address."""
    if not isinstance(email, str):
        raise ValidationError("Email must be a text string.")
    cleaned = email.strip()
    if not cleaned or not EMAIL_PATTERN.fullmatch(cleaned):
        raise ValidationError(
            "Invalid email format. Example: customer@example.com."
        )
    return cleaned


def validate_mobile(mobile: str) -> str:
    """Validate and return a 10-digit Indian mobile number starting with 6-9."""
    if not isinstance(mobile, str):
        raise ValidationError("Mobile number must be a text string.")
    cleaned = mobile.strip()
    if not MOBILE_PATTERN.fullmatch(cleaned):
        raise ValidationError(
            "Invalid mobile number. Expected 10 digits starting with 6, 7, 8, or 9."
        )
    return cleaned


def validate_account_type(account_type: str) -> str:
    """Validate account type is Savings or Current."""
    if not isinstance(account_type, str) or account_type not in ACCOUNT_TYPES:
        raise ValidationError("Invalid account type. Must be 'Savings' or 'Current'.")
    return account_type


def validate_account_status(status: str) -> str:
    """Validate account status is ACTIVE or CLOSED."""
    if not isinstance(status, str) or status not in ACCOUNT_STATUSES:
        raise ValidationError("Invalid account status. Must be 'ACTIVE' or 'CLOSED'.")
    return status


def validate_transaction_amount(raw_amount) -> int:
    """Validate a whole-rupee transaction amount between 1 and MAX_TRANSACTION_AMOUNT."""
    if is_strict_int(raw_amount):
        amount = raw_amount
    elif isinstance(raw_amount, str):
        cleaned = raw_amount.strip()
        if not DIGITS_ONLY_PATTERN.fullmatch(cleaned):
            raise ValidationError(
                f"Invalid amount. Enter a whole number between {MIN_TRANSACTION_AMOUNT} and {MAX_TRANSACTION_AMOUNT} (no decimals, symbols, or commas)."
            )
        amount = int(cleaned)
    else:
        raise ValidationError(
            f"Invalid amount. Enter a whole number between {MIN_TRANSACTION_AMOUNT} and {MAX_TRANSACTION_AMOUNT}."
        )

    if amount < MIN_TRANSACTION_AMOUNT or amount > MAX_TRANSACTION_AMOUNT:
        raise ValidationError(
            f"Amount must be between {MIN_TRANSACTION_AMOUNT} and {MAX_TRANSACTION_AMOUNT} inclusive."
        )
    return amount


def validate_timestamp(date_str: str) -> str:
    """Validate timestamp matches TIMESTAMP_FORMAT."""
    if not isinstance(date_str, str):
        raise ValidationError("Transaction date must be a string.")
    try:
        datetime.strptime(date_str, TIMESTAMP_FORMAT)
    except ValueError as exc:
        raise ValidationError(
            f"Invalid timestamp '{date_str}'. Expected format YYYY-MM-DD HH:MM:SS."
        ) from exc
    return date_str


def validate_menu_choice(raw_choice: str, valid_choices: tuple[str, ...] | list[str]) -> str:
    """Validate that the trimmed menu input matches one of the displayed numeric choices."""
    if not isinstance(raw_choice, str):
        raise ValidationError("Menu choice must be a string.")
    cleaned = raw_choice.strip()
    if cleaned not in valid_choices:
        raise ValidationError(
            f"Invalid choice '{cleaned}'. Please enter one of: {', '.join(valid_choices)}."
        )
    return cleaned
