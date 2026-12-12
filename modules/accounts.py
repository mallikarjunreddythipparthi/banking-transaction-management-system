"""Account management business logic."""

import copy

from modules.exceptions import (
    AccountClosedError,
    AccountClosureError,
    DuplicateRecordError,
    IdentifierExhaustedError,
    RecordNotFoundError,
)
from modules.storage import StorageManager
from modules.validators import (
    MAX_TRANSACTION_AMOUNT,
    validate_account_number,
    validate_account_type,
    validate_customer_id,
)

FIRST_ACCOUNT_NUMBER = 10000000001
MAX_ACCOUNT_NUMBER = 99999999999


class AccountManager:
    """Handles account creation, listing, searching, and zero-balance closure."""

    def __init__(self, storage: StorageManager):
        self.storage = storage

    @staticmethod
    def _generate_next_account_number(accounts: list[dict]) -> str:
        """Generate the next sequential 11-digit account number."""
        existing_numbers = {a["account_number"] for a in accounts}
        max_num = FIRST_ACCOUNT_NUMBER - 1
        for account in accounts:
            num = int(account["account_number"])
            if num > max_num:
                max_num = num

        next_num = max_num + 1
        if next_num > MAX_ACCOUNT_NUMBER:
            raise IdentifierExhaustedError(
                "Maximum 11-digit account number (99999999999) reached."
            )

        candidate_number = f"{next_num:011d}"
        if candidate_number in existing_numbers:
            raise IdentifierExhaustedError(
                f"Generated Account Number '{candidate_number}' already exists."
            )
        return candidate_number

    def create_account(self, customer_id: str, account_type: str) -> dict:
        """Create one lifetime account with ₹0 opening balance for an existing customer."""
        cleaned_cid = validate_customer_id(customer_id)
        cleaned_type = validate_account_type(account_type)

        candidate = self.storage.get_candidate_copy()

        customer_exists = any(
            c["customer_id"] == cleaned_cid for c in candidate["customers"]
        )
        if not customer_exists:
            raise RecordNotFoundError(
                f"Cannot create account: customer '{cleaned_cid}' does not exist."
            )

        for existing_account in candidate["accounts"]:
            if existing_account["customer_id"] == cleaned_cid:
                raise DuplicateRecordError(
                    f"Customer '{cleaned_cid}' already has account '{existing_account['account_number']}' "
                    f"(status: {existing_account['status']}). Only one lifetime account is permitted."
                )

        account_number = self._generate_next_account_number(candidate["accounts"])
        new_account = {
            "account_number": account_number,
            "customer_id": cleaned_cid,
            "account_type": cleaned_type,
            "balance": 0,
            "status": "ACTIVE",
        }
        candidate["accounts"].append(new_account)
        self.storage.commit_candidate(candidate)
        return copy.deepcopy(new_account)

    def list_accounts(self) -> list[dict]:
        """Return copies of all account records (both ACTIVE and CLOSED)."""
        return copy.deepcopy(self.storage.data["accounts"])

    def get_account_by_number(self, account_number: str) -> dict:
        """Return the account matching account_number, or raise RecordNotFoundError."""
        cleaned_acc = validate_account_number(account_number)
        for account in self.storage.data["accounts"]:
            if account["account_number"] == cleaned_acc:
                return copy.deepcopy(account)
        raise RecordNotFoundError(
            f"Valid format, but no account found with number '{cleaned_acc}'."
        )

    def get_account_by_customer_id(self, customer_id: str) -> dict:
        """Return the account belonging to customer_id, or raise RecordNotFoundError."""
        cleaned_cid = validate_customer_id(customer_id)
        customer_exists = any(
            c["customer_id"] == cleaned_cid for c in self.storage.data["customers"]
        )
        if not customer_exists:
            raise RecordNotFoundError(
                f"Valid format, but no customer found with ID '{cleaned_cid}'."
            )

        for account in self.storage.data["accounts"]:
            if account["customer_id"] == cleaned_cid:
                return copy.deepcopy(account)
        raise RecordNotFoundError(
            f"Customer '{cleaned_cid}' exists but does not have an account."
        )

    def close_account(self, account_number: str) -> dict:
        """Close an ACTIVE account only when its balance is exactly zero."""
        cleaned_acc = validate_account_number(account_number)
        candidate = self.storage.get_candidate_copy()

        target_account = None
        for account in candidate["accounts"]:
            if account["account_number"] == cleaned_acc:
                target_account = account
                break

        if target_account is None:
            raise RecordNotFoundError(
                f"No account found with number '{cleaned_acc}'."
            )

        if target_account["status"] == "CLOSED":
            raise AccountClosedError(
                f"Account '{cleaned_acc}' is already CLOSED."
            )

        if target_account["balance"] != 0:
            raise AccountClosureError(
                f"Cannot close account '{cleaned_acc}' because its balance is {target_account['balance']}. "
                f"Withdraw the remaining balance using normal withdrawals (up to {MAX_TRANSACTION_AMOUNT} per transaction) until balance reaches 0."
            )

        target_account["status"] = "CLOSED"
        self.storage.commit_candidate(candidate)
        return copy.deepcopy(target_account)
