"""Transaction processing (deposit, withdraw, balance, history) with single-commit safety."""

import copy
from datetime import datetime

from modules.exceptions import (
    AccountClosedError,
    IdentifierExhaustedError,
    InsufficientFundsError,
    RecordNotFoundError,
)
from modules.storage import StorageManager
from modules.validators import (
    TIMESTAMP_FORMAT,
    validate_account_number,
    validate_transaction_amount,
)

MAX_TRANSACTION_SEQUENCE = 99999


class TransactionManager:
    """Handles deposits, withdrawals, balance checks, and transaction history."""

    def __init__(self, storage: StorageManager):
        self.storage = storage

    @staticmethod
    def _generate_next_transaction_id(transactions: list[dict]) -> str:
        """Generate the next sequential TXN00001..TXN99999 identifier."""
        existing_ids = {t["transaction_id"] for t in transactions}
        max_seq = 0
        for txn in transactions:
            seq = int(txn["transaction_id"][3:])
            if seq > max_seq:
                max_seq = seq

        next_seq = max_seq + 1
        if next_seq > MAX_TRANSACTION_SEQUENCE:
            raise IdentifierExhaustedError(
                "Transaction ID limit (TXN99999) has been reached. Cannot record transaction."
            )

        candidate_id = f"TXN{next_seq:05d}"
        if candidate_id in existing_ids:
            raise IdentifierExhaustedError(
                f"Generated Transaction ID '{candidate_id}' already exists."
            )
        return candidate_id

    def _execute_transaction(
        self, account_number: str, raw_amount, transaction_type: str
    ) -> dict:
        """Validate rules, update candidate balance and ledger together, and commit atomically."""
        cleaned_acc = validate_account_number(account_number)
        amount = validate_transaction_amount(raw_amount)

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
                f"Transaction rejected: account '{cleaned_acc}' is CLOSED."
            )

        current_balance = target_account["balance"]
        if transaction_type == "DEPOSIT":
            new_balance = current_balance + amount
        else:
            if amount > current_balance:
                raise InsufficientFundsError(
                    f"Insufficient balance. Available balance is {current_balance}, requested withdrawal is {amount}."
                )
            new_balance = current_balance - amount

        txn_id = self._generate_next_transaction_id(candidate["transactions"])
        timestamp = datetime.now().strftime(TIMESTAMP_FORMAT)

        txn_record = {
            "transaction_id": txn_id,
            "account_number": cleaned_acc,
            "transaction_type": transaction_type,
            "amount": amount,
            "date": timestamp,
            "balance_after_transaction": new_balance,
        }

        target_account["balance"] = new_balance
        candidate["transactions"].append(txn_record)
        self.storage.commit_candidate(candidate)
        return copy.deepcopy(txn_record)

    def deposit(self, account_number: str, raw_amount) -> dict:
        """Deposit a whole-rupee amount (1..100000) into an ACTIVE account."""
        return self._execute_transaction(account_number, raw_amount, "DEPOSIT")

    def withdraw(self, account_number: str, raw_amount) -> dict:
        """Withdraw a whole-rupee amount (1..100000) from an ACTIVE account."""
        return self._execute_transaction(account_number, raw_amount, "WITHDRAWAL")

    def check_balance(self, account_number: str) -> dict:
        """Return account details including stored balance (read-only; works for ACTIVE and CLOSED)."""
        cleaned_acc = validate_account_number(account_number)
        for account in self.storage.data["accounts"]:
            if account["account_number"] == cleaned_acc:
                return copy.deepcopy(account)
        raise RecordNotFoundError(f"No account found with number '{cleaned_acc}'.")

    def get_transaction_history(self, account_number: str) -> tuple[dict, list[dict]]:
        """Return (account, transactions_in_order) for an existing account (ACTIVE or CLOSED)."""
        account = self.check_balance(account_number)
        cleaned_acc = account["account_number"]
        history = [
            copy.deepcopy(txn)
            for txn in self.storage.data["transactions"]
            if txn["account_number"] == cleaned_acc
        ]
        return account, history
