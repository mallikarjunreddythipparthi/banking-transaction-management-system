"""Centralized JSON storage, schema validation, reconciliation, and atomic persistence."""

import copy
import json
import os
import tempfile

from modules.exceptions import DataIntegrityError, StorageError
from modules.validators import (
    ACCOUNT_STATUSES,
    ACCOUNT_TYPES,
    TRANSACTION_TYPES,
    is_strict_int,
    validate_account_number,
    validate_customer_id,
    validate_email,
    validate_mobile,
    validate_name,
    validate_timestamp,
    validate_transaction_amount,
    validate_transaction_id,
)


def empty_banking_data() -> dict:
    """Return a fresh empty banking dataset structure."""
    return {
        "customers": [],
        "accounts": [],
        "transactions": [],
    }


def atomic_write_json(file_path: str, payload: dict) -> None:
    """Write JSON data to a temporary file in the same directory and replace atomically."""
    target_dir = os.path.dirname(os.path.abspath(file_path))
    os.makedirs(target_dir, exist_ok=True)
    temp_path = None
    try:
        fd, temp_path = tempfile.mkstemp(
            prefix=".tmp_",
            suffix=".json",
            dir=target_dir,
            text=True,
        )
        with os.fdopen(fd, "w", encoding="utf-8") as temp_file:
            json.dump(payload, temp_file, indent=4)
            temp_file.write("\n")
            temp_file.flush()
            os.fsync(temp_file.fileno())
        os.replace(temp_path, file_path)
        temp_path = None
    except (OSError, TypeError, ValueError) as exc:
        raise StorageError(f"Failed to write JSON file '{file_path}': {exc}") from exc
    finally:
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                pass


class StorageManager:
    """Manages loading, validating, cloning, and atomically saving banking_data.json."""

    def __init__(self, data_file_path: str):
        self.data_file_path = os.path.abspath(data_file_path)
        self._data: dict | None = None

    @property
    def data(self) -> dict:
        """Return the active validated in-memory dataset."""
        if self._data is None:
            raise StorageError("Banking data has not been loaded.")
        return self._data

    def exists(self) -> bool:
        """Return True if the banking JSON file exists on disk."""
        return os.path.exists(self.data_file_path)

    def initialize_empty(self) -> dict:
        """Create and persist a fresh empty banking dataset."""
        fresh = empty_banking_data()
        self.validate_dataset(fresh)
        atomic_write_json(self.data_file_path, fresh)
        self._data = fresh
        return self._data

    def load_data(self) -> dict:
        """Load and validate banking_data.json from disk."""
        if not os.path.exists(self.data_file_path):
            raise DataIntegrityError(
                f"Banking data file not found at '{self.data_file_path}'. "
                "Restore a known-good backup or start in a separate clean directory."
            )

        try:
            with open(self.data_file_path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
        except json.JSONDecodeError as exc:
            raise DataIntegrityError(
                f"Banking data file '{self.data_file_path}' contains malformed JSON: {exc}. "
                "Restore a valid backup; existing file was not modified."
            ) from exc
        except OSError as exc:
            raise StorageError(
                f"Unable to read banking data file '{self.data_file_path}': {exc}"
            ) from exc

        self.validate_dataset(loaded)
        self._data = loaded
        return self._data

    def get_candidate_copy(self) -> dict:
        """Return an independent deep copy of the current dataset for mutation."""
        return copy.deepcopy(self.data)

    def commit_candidate(self, candidate: dict) -> dict:
        """Validate candidate dataset, write safely to disk, then adopt in memory."""
        self.validate_dataset(candidate)
        atomic_write_json(self.data_file_path, candidate)
        self._data = candidate
        return self._data

    @staticmethod
    def validate_dataset(dataset: dict) -> None:
        """Validate top-level schema, record fields, uniqueness, links, and balance reconciliation."""
        if not isinstance(dataset, dict):
            raise DataIntegrityError("Top-level banking data must be a JSON object.")

        expected_keys = {"customers", "accounts", "transactions"}
        if set(dataset.keys()) != expected_keys:
            raise DataIntegrityError(
                "Banking data must contain exactly the keys: customers, accounts, transactions."
            )

        for key in expected_keys:
            if not isinstance(dataset[key], list):
                raise DataIntegrityError(f"Top-level '{key}' field must be a list.")

        customers_by_id = StorageManager._validate_customers(dataset["customers"])
        accounts_by_number = StorageManager._validate_accounts(
            dataset["accounts"], customers_by_id
        )
        StorageManager._validate_and_reconcile_transactions(
            dataset["transactions"], accounts_by_number
        )

    @staticmethod
    def _validate_customers(customers: list) -> dict:
        required_keys = {"customer_id", "name", "email", "mobile"}
        seen_ids: dict[str, dict] = {}
        seen_emails: set[str] = set()
        seen_mobiles: set[str] = set()

        for idx, customer in enumerate(customers):
            if not isinstance(customer, dict) or set(customer.keys()) != required_keys:
                raise DataIntegrityError(
                    f"Customer record at index {idx} has invalid structure."
                )
            try:
                cid = validate_customer_id(customer["customer_id"])
                name = validate_name(customer["name"])
                email = validate_email(customer["email"])
                mobile = validate_mobile(customer["mobile"])
            except Exception as exc:
                raise DataIntegrityError(
                    f"Invalid customer record at index {idx}: {exc}"
                ) from exc

            if customer["customer_id"] != cid or customer["name"] != name:
                raise DataIntegrityError(
                    f"Customer record '{cid}' has unnormalized ID or name."
                )
            if customer["email"] != email or customer["mobile"] != mobile:
                raise DataIntegrityError(
                    f"Customer record '{cid}' has unnormalized email or mobile."
                )

            if cid in seen_ids:
                raise DataIntegrityError(f"Duplicate customer ID '{cid}'.")
            email_key = email.lower()
            if email_key in seen_emails:
                raise DataIntegrityError(f"Duplicate customer email '{email}'.")
            if mobile in seen_mobiles:
                raise DataIntegrityError(f"Duplicate customer mobile '{mobile}'.")

            seen_ids[cid] = customer
            seen_emails.add(email_key)
            seen_mobiles.add(mobile)

        return seen_ids

    @staticmethod
    def _validate_accounts(accounts: list, customers_by_id: dict) -> dict:
        required_keys = {"account_number", "customer_id", "account_type", "balance", "status"}
        seen_accounts: dict[str, dict] = {}
        customers_with_account: set[str] = set()

        for idx, account in enumerate(accounts):
            if not isinstance(account, dict) or set(account.keys()) != required_keys:
                raise DataIntegrityError(
                    f"Account record at index {idx} has invalid structure."
                )
            try:
                acc_num = validate_account_number(account["account_number"])
                cid = validate_customer_id(account["customer_id"])
            except Exception as exc:
                raise DataIntegrityError(
                    f"Invalid account identifier at index {idx}: {exc}"
                ) from exc

            if account["account_number"] != acc_num or account["customer_id"] != cid:
                raise DataIntegrityError(
                    f"Account record '{acc_num}' has unnormalized identifier."
                )
            if acc_num in seen_accounts:
                raise DataIntegrityError(f"Duplicate account number '{acc_num}'.")
            if cid not in customers_by_id:
                raise DataIntegrityError(
                    f"Orphan account '{acc_num}': references nonexistent customer '{cid}'."
                )
            if cid in customers_with_account:
                raise DataIntegrityError(
                    f"Customer '{cid}' has more than one account."
                )
            if account["account_type"] not in ACCOUNT_TYPES:
                raise DataIntegrityError(
                    f"Account '{acc_num}' has invalid type '{account['account_type']}'."
                )
            if account["status"] not in ACCOUNT_STATUSES:
                raise DataIntegrityError(
                    f"Account '{acc_num}' has invalid status '{account['status']}'."
                )

            balance = account["balance"]
            if not is_strict_int(balance) or balance < 0:
                raise DataIntegrityError(
                    f"Account '{acc_num}' has invalid balance '{balance}'. Must be a non-negative integer."
                )
            if account["status"] == "CLOSED" and balance != 0:
                raise DataIntegrityError(
                    f"Closed account '{acc_num}' must have zero balance, found {balance}."
                )

            seen_accounts[acc_num] = account
            customers_with_account.add(cid)

        return seen_accounts

    @staticmethod
    def _validate_and_reconcile_transactions(
        transactions: list, accounts_by_number: dict
    ) -> None:
        required_keys = {
            "transaction_id",
            "account_number",
            "transaction_type",
            "amount",
            "date",
            "balance_after_transaction",
        }
        seen_txn_ids: set[str] = set()
        running_balances: dict[str, int] = {acc_num: 0 for acc_num in accounts_by_number}

        for idx, txn in enumerate(transactions):
            if not isinstance(txn, dict) or set(txn.keys()) != required_keys:
                raise DataIntegrityError(
                    f"Transaction record at index {idx} has invalid structure."
                )
            try:
                txn_id = validate_transaction_id(txn["transaction_id"])
                acc_num = validate_account_number(txn["account_number"])
                validate_timestamp(txn["date"])
            except Exception as exc:
                raise DataIntegrityError(
                    f"Invalid transaction record at index {idx}: {exc}"
                ) from exc

            if txn["transaction_id"] != txn_id or txn["account_number"] != acc_num:
                raise DataIntegrityError(
                    f"Transaction '{txn_id}' has unnormalized identifier."
                )
            if txn_id in seen_txn_ids:
                raise DataIntegrityError(f"Duplicate transaction ID '{txn_id}'.")
            if acc_num not in accounts_by_number:
                raise DataIntegrityError(
                    f"Orphan transaction '{txn_id}': references nonexistent account '{acc_num}'."
                )

            txn_type = txn["transaction_type"]
            if txn_type not in TRANSACTION_TYPES:
                raise DataIntegrityError(
                    f"Transaction '{txn_id}' has invalid type '{txn_type}'."
                )

            amount = txn["amount"]
            if not is_strict_int(amount):
                raise DataIntegrityError(
                    f"Transaction '{txn_id}' amount must be an integer."
                )
            try:
                validate_transaction_amount(amount)
            except Exception as exc:
                raise DataIntegrityError(
                    f"Transaction '{txn_id}' has invalid amount: {exc}"
                ) from exc

            after_bal = txn["balance_after_transaction"]
            if not is_strict_int(after_bal) or after_bal < 0:
                raise DataIntegrityError(
                    f"Transaction '{txn_id}' has invalid resulting balance '{after_bal}'."
                )

            if txn_type == "DEPOSIT":
                expected_bal = running_balances[acc_num] + amount
            else:
                expected_bal = running_balances[acc_num] - amount
                if expected_bal < 0:
                    raise DataIntegrityError(
                        f"Transaction '{txn_id}' causes negative balance on account '{acc_num}'."
                    )

            if after_bal != expected_bal:
                raise DataIntegrityError(
                    f"Balance mismatch on transaction '{txn_id}' for account '{acc_num}': "
                    f"expected {expected_bal}, found {after_bal}."
                )

            running_balances[acc_num] = expected_bal
            seen_txn_ids.add(txn_id)

        for acc_num, account in accounts_by_number.items():
            if account["balance"] != running_balances[acc_num]:
                raise DataIntegrityError(
                    f"Account '{acc_num}' stored balance ({account['balance']}) does not match "
                    f"reconciled transaction total ({running_balances[acc_num]})."
                )
