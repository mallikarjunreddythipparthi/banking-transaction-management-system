"""Reporting and JSON export for the five required banking reports."""

import copy
import os
from datetime import datetime

from modules.exceptions import RecordNotFoundError, ValidationError
from modules.storage import StorageManager, atomic_write_json
from modules.validators import (
    TIMESTAMP_FORMAT,
    validate_account_number,
    validate_customer_id,
)

REPORT_TYPES = {
    "account_balance": "Account Balance Report",
    "transaction_history": "Transaction History Report",
    "customer_accounts": "Customer Accounts Report",
    "total_deposits": "Total Deposits Report",
    "total_withdrawals": "Total Withdrawals Report",
}


class ReportManager:
    """Builds individual and consolidated reports and exports them safely to JSON."""

    def __init__(self, storage: StorageManager, reports_dir: str):
        self.storage = storage
        self.reports_dir = os.path.abspath(reports_dir)

    def _resolve_individual(self, lookup_by: str, identifier: str) -> tuple[dict, dict | None, str]:
        """Resolve (customer_copy, account_copy_or_None, cleaned_identifier)."""
        data = self.storage.data
        if lookup_by == "customer_id":
            cleaned_id = validate_customer_id(identifier)
            customer = next(
                (c for c in data["customers"] if c["customer_id"] == cleaned_id),
                None,
            )
            if customer is None:
                raise RecordNotFoundError(
                    f"No customer found with ID '{cleaned_id}'."
                )
            account = next(
                (a for a in data["accounts"] if a["customer_id"] == cleaned_id),
                None,
            )
            return copy.deepcopy(customer), copy.deepcopy(account), cleaned_id

        if lookup_by == "account_number":
            cleaned_acc = validate_account_number(identifier)
            account = next(
                (a for a in data["accounts"] if a["account_number"] == cleaned_acc),
                None,
            )
            if account is None:
                raise RecordNotFoundError(
                    f"No account found with number '{cleaned_acc}'."
                )
            customer = next(
                (
                    c
                    for c in data["customers"]
                    if c["customer_id"] == account["customer_id"]
                ),
                None,
            )
            if customer is None:
                raise RecordNotFoundError(
                    f"Customer '{account['customer_id']}' linked to account '{cleaned_acc}' was not found."
                )
            return copy.deepcopy(customer), copy.deepcopy(account), cleaned_acc

        raise ValidationError("Lookup method must be 'customer_id' or 'account_number'.")

    def generate_report(
        self,
        report_type: str,
        scope: str,
        lookup_by: str | None = None,
        identifier: str | None = None,
    ) -> dict:
        """Generate one of the 5 reports for 'individual' or 'all' scope."""
        if report_type not in REPORT_TYPES:
            raise ValidationError(f"Unsupported report type '{report_type}'.")
        if scope not in ("individual", "all"):
            raise ValidationError("Report scope must be 'individual' or 'all'.")

        generated_at = datetime.now().strftime(TIMESTAMP_FORMAT)
        data = self.storage.data

        if scope == "individual":
            if lookup_by is None or identifier is None:
                raise ValidationError(
                    "Individual reports require a lookup method and identifier."
                )
            customer, account, cleaned_id = self._resolve_individual(
                lookup_by, identifier
            )
            report_data = self._build_individual_data(
                report_type, customer, account, data["transactions"]
            )
            return {
                "report_title": REPORT_TYPES[report_type],
                "report_type": report_type,
                "scope": "Individual Customer",
                "lookup_by": lookup_by,
                "lookup_identifier": cleaned_id,
                "generated_at": generated_at,
                "data": report_data,
            }

        report_data = self._build_consolidated_data(report_type, data)
        return {
            "report_title": REPORT_TYPES[report_type],
            "report_type": report_type,
            "scope": "All Customers",
            "lookup_by": None,
            "lookup_identifier": None,
            "generated_at": generated_at,
            "data": report_data,
        }

    @staticmethod
    def _build_individual_data(
        report_type: str,
        customer: dict,
        account: dict | None,
        all_transactions: list[dict],
    ) -> dict:
        has_account = account is not None
        acc_num = account["account_number"] if has_account else None
        acc_txns = (
            [copy.deepcopy(t) for t in all_transactions if t["account_number"] == acc_num]
            if has_account
            else []
        )

        if report_type == "account_balance":
            return {
                "customer_id": customer["customer_id"],
                "customer_name": customer["name"],
                "has_account": has_account,
                "account": account,
            }

        if report_type == "transaction_history":
            return {
                "customer_id": customer["customer_id"],
                "customer_name": customer["name"],
                "has_account": has_account,
                "account_number": acc_num,
                "account_status": account["status"] if has_account else None,
                "transaction_count": len(acc_txns),
                "transactions": acc_txns,
            }

        if report_type == "customer_accounts":
            return {
                "customer": customer,
                "has_account": has_account,
                "account": account,
            }

        if report_type == "total_deposits":
            deposits = [t for t in acc_txns if t["transaction_type"] == "DEPOSIT"]
            return {
                "customer_id": customer["customer_id"],
                "customer_name": customer["name"],
                "has_account": has_account,
                "account_number": acc_num,
                "account_status": account["status"] if has_account else None,
                "deposit_count": len(deposits),
                "total_deposits": sum(t["amount"] for t in deposits),
            }

        # report_type == "total_withdrawals"
        withdrawals = [t for t in acc_txns if t["transaction_type"] == "WITHDRAWAL"]
        return {
            "customer_id": customer["customer_id"],
            "customer_name": customer["name"],
            "has_account": has_account,
            "account_number": acc_num,
            "account_status": account["status"] if has_account else None,
            "withdrawal_count": len(withdrawals),
            "total_withdrawals": sum(t["amount"] for t in withdrawals),
        }

    @staticmethod
    def _build_consolidated_data(report_type: str, data: dict) -> dict:
        if report_type == "account_balance":
            accounts = copy.deepcopy(data["accounts"])
            return {
                "total_accounts": len(accounts),
                "accounts": accounts,
            }

        if report_type == "transaction_history":
            transactions = copy.deepcopy(data["transactions"])
            return {
                "transaction_count": len(transactions),
                "transactions": transactions,
            }

        if report_type == "customer_accounts":
            accounts_by_cid = {
                a["customer_id"]: a for a in data["accounts"]
            }
            records = []
            for customer in data["customers"]:
                acc = accounts_by_cid.get(customer["customer_id"])
                records.append(
                    {
                        "customer": copy.deepcopy(customer),
                        "has_account": acc is not None,
                        "account": copy.deepcopy(acc) if acc is not None else None,
                    }
                )
            return {
                "total_customers": len(records),
                "records": records,
            }

        if report_type == "total_deposits":
            deposits = [
                t for t in data["transactions"] if t["transaction_type"] == "DEPOSIT"
            ]
            return {
                "deposit_count": len(deposits),
                "total_deposits": sum(t["amount"] for t in deposits),
            }

        # report_type == "total_withdrawals"
        withdrawals = [
            t for t in data["transactions"] if t["transaction_type"] == "WITHDRAWAL"
        ]
        return {
            "withdrawal_count": len(withdrawals),
            "total_withdrawals": sum(t["amount"] for t in withdrawals),
        }

    def export_report(self, report_payload: dict) -> str:
        """Export a generated report dictionary to a unique JSON file in reports_dir."""
        os.makedirs(self.reports_dir, exist_ok=True)
        report_type = report_payload["report_type"]
        scope_slug = (
            "individual"
            if report_payload["scope"] == "Individual Customer"
            else "all"
        )
        file_stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        base_name = f"{report_type}_{scope_slug}_{file_stamp}"
        candidate_path = os.path.join(self.reports_dir, f"{base_name}.json")

        counter = 1
        while os.path.exists(candidate_path):
            candidate_path = os.path.join(
                self.reports_dir, f"{base_name}_{counter}.json"
            )
            counter += 1

        atomic_write_json(candidate_path, report_payload)
        return candidate_path
