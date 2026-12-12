"""Comprehensive isolated standard-library test suite for Banking & Transaction Management System."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from main import BankingCLI
from modules.accounts import AccountManager
from modules.auth import AuthManager
from modules.customers import CustomerManager
from modules.exceptions import (
    AccountClosedError,
    AccountClosureError,
    AuthenticationError,
    DataIntegrityError,
    DuplicateRecordError,
    IdentifierExhaustedError,
    InsufficientFundsError,
    RecordNotFoundError,
    StorageError,
    ValidationError,
)
from modules.reports import ReportManager
from modules.storage import StorageManager
from modules.transactions import TransactionManager
from modules.validators import MAX_TRANSACTION_AMOUNT


class IsolatedBankTestCase(unittest.TestCase):
    """Base test case providing a clean temporary directory for each test."""

    def setUp(self):
        self.temp_dir_obj = tempfile.TemporaryDirectory()
        self.base_dir = self.temp_dir_obj.name
        self.data_dir = os.path.join(self.base_dir, "data")
        self.reports_dir = os.path.join(self.base_dir, "reports")
        self.banking_file = os.path.join(self.data_dir, "banking_data.json")
        self.admin_file = os.path.join(self.data_dir, "admin.json")

        self.storage = StorageManager(self.banking_file)
        self.auth = AuthManager(self.admin_file)
        self.customers = CustomerManager(self.storage)
        self.accounts = AccountManager(self.storage)
        self.transactions = TransactionManager(self.storage)
        self.reports = ReportManager(self.storage, self.reports_dir)

    def tearDown(self):
        self.temp_dir_obj.cleanup()

    def init_fresh_bank(self):
        os.makedirs(self.data_dir, exist_ok=True)
        self.auth.create_admin("admin", "SecretPass1", "SecretPass1")
        self.storage.initialize_empty()

    def create_sample_customer_and_account(self, account_type="Savings"):
        cust = self.customers.create_customer(
            "Sample Customer", "sample@example.com", "9876543210"
        )
        acc = self.accounts.create_account(cust["customer_id"], account_type)
        return cust, acc


class TestAuthentication(IsolatedBankTestCase):
    """Tests A01-A06: First-run admin setup, hashing, login attempts, logout, restart."""

    def test_a01_a06_setup_hash_and_restart_login(self):
        self.assertFalse(self.auth.exists())
        self.assertFalse(self.storage.exists())

        record = self.auth.create_admin("bankadmin", "Pass@123", "Pass@123")
        self.storage.initialize_empty()

        self.assertTrue(self.auth.exists())
        self.assertNotIn("Pass@123", json.dumps(record))
        with open(self.admin_file, "r", encoding="utf-8") as f:
            raw_text = f.read()
        self.assertNotIn("Pass@123", raw_text)
        self.assertEqual(record["username"], "bankadmin")

        # Simulate restart with fresh manager instances
        auth_restarted = AuthManager(self.admin_file)
        self.assertTrue(auth_restarted.verify_login("bankadmin", "Pass@123"))
        self.assertFalse(auth_restarted.verify_login("bankadmin", "WrongPass"))
        self.assertFalse(auth_restarted.verify_login("other", "Pass@123"))

        # Existing credentials cannot be recreated/overwritten
        with self.assertRaises(AuthenticationError):
            auth_restarted.create_admin("newadmin", "NewPass1", "NewPass1")

    def test_a02_blank_or_mismatched_credentials_rejected(self):
        os.makedirs(self.data_dir, exist_ok=True)
        for bad_args in [
            ("", "Pass1", "Pass1"),
            ("   ", "Pass1", "Pass1"),
            ("admin", "", ""),
            ("admin", "   ", "   "),
            ("admin", "Pass1", "Pass2"),
        ]:
            with self.assertRaises(AuthenticationError):
                self.auth.create_admin(*bad_args)
            self.assertFalse(self.auth.exists())

    def test_a03_a04_a05_cli_login_failures_logout_and_relogin(self):
        # First-launch setup (mismatched first, then valid), followed by 3 failures -> terminate
        cli = BankingCLI(base_dir=self.base_dir)
        inputs_fail = iter(
            [
                "admin",
                "Pass1",
                "Mismatch",  # A02 retry
                "admin",
                "CorrectPass",
                "CorrectPass",  # A01 setup
                "1",  # Login
                "admin",
                "wrong1",
                "admin",
                "wrong2",
                "wronguser",
                "wrong3",
            ]
        )
        with patch("builtins.input", lambda _: next(inputs_fail)), patch(
            "main.prompt_password", lambda _: next(inputs_fail)
        ):
            code = cli.run()
        self.assertEqual(code, 1)  # Terminated after 3 consecutive failed attempts

        # Restart and verify login -> logout -> login -> exit (A03, A05, A06)
        cli2 = BankingCLI(base_dir=self.base_dir)
        inputs_ok = iter(
            [
                "1",  # Login
                "admin",
                "wrong1",  # 1 failed attempt
                "admin",
                "CorrectPass",  # succeeds, resets attempts
                "5",  # Logout
                "1",  # Login again with fresh 3-attempt allowance
                "admin",
                "wrongA",
                "admin",
                "wrongB",
                "admin",
                "CorrectPass",  # succeeds on 3rd attempt
                "6",  # Exit
            ]
        )
        with patch("builtins.input", lambda _: next(inputs_ok)), patch(
            "main.prompt_password", lambda _: next(inputs_ok)
        ):
            code2 = cli2.run()
        self.assertEqual(code2, 0)


class TestCustomerManagement(IsolatedBankTestCase):
    """Tests C01-C10: Customer creation, validation, uniqueness, search, and updates."""

    def setUp(self):
        super().setUp()
        self.init_fresh_bank()

    def test_c01_create_valid_customer(self):
        c1 = self.customers.create_customer(
            "Sample Customer", "sample@example.com", "9876543210"
        )
        self.assertEqual(c1["customer_id"], "BANK00001")
        c2 = self.customers.create_customer(
            "Second Person", "second@example.com", "6123456789"
        )
        self.assertEqual(c2["customer_id"], "BANK00002")

    def test_c02_invalid_customer_inputs_rejected(self):
        bad_cases = [
            ("", "a@example.com", "9876543210"),
            ("   ", "a@example.com", "9876543210"),
            ("Alice123", "a@example.com", "9876543210"),
            ("Alice", "not-an-email", "9876543210"),
            ("Alice", "a@example", "9876543210"),
            ("Alice", "a@example.com", "5876543210"),  # does not start with 6-9
            ("Alice", "a@example.com", "987654321"),   # 9 digits
            ("Alice", "a@example.com", "98765432101"), # 11 digits
            ("Alice", "a@example.com", "98765abc10"),
        ]
        for name, email, mobile in bad_cases:
            with self.assertRaises(ValidationError):
                self.customers.create_customer(name, email, mobile)
        self.assertEqual(len(self.customers.list_customers()), 0)

    def test_c03_c04_duplicate_email_case_variant_and_mobile(self):
        self.customers.create_customer(
            "Sample Customer", "Sample@Example.com", "9876543210"
        )
        with self.assertRaises(DuplicateRecordError):
            self.customers.create_customer(
                "Other Person", "sample@example.com", "9876543211"
            )
        with self.assertRaises(DuplicateRecordError):
            self.customers.create_customer(
                "Other Person", "other@example.com", "9876543210"
            )
        self.assertEqual(len(self.customers.list_customers()), 1)

    def test_c05_c06_c07_list_and_search_customers(self):
        self.customers.create_customer("Aarav Sharma", "aarav@example.com", "9111111111")
        self.customers.create_customer("Aarav Verma", "verma@example.com", "8222222222")

        self.assertEqual(len(self.customers.list_customers()), 2)
        self.assertEqual(
            len(self.customers.search_customers("customer_id", "BANK00001")), 1
        )
        self.assertEqual(
            len(self.customers.search_customers("email", "AARAV@EXAMPLE.COM")), 1
        )
        self.assertEqual(
            len(self.customers.search_customers("mobile", "8222222222")), 1
        )
        # C06: Multiple customers matching same valid name
        matches = self.customers.search_customers("name", "aarav")
        self.assertEqual(len(matches), 2)

        # C07: Invalid format vs unknown valid format
        with self.assertRaises(ValidationError):
            self.customers.search_customers("customer_id", "BAD123")
        self.assertEqual(
            self.customers.search_customers("customer_id", "BANK99999"), []
        )

    def test_c08_c09_c10_update_customer(self):
        self.customers.create_customer("First User", "first@example.com", "9111111111")
        self.customers.create_customer("Second User", "second@example.com", "9222222222")

        # C08: Update valid fields
        updated = self.customers.update_customer("BANK00001", "name", "First Updated")
        self.assertEqual(updated["name"], "First Updated")
        self.assertEqual(updated["email"], "first@example.com")

        # C09: Update to own existing email/mobile (case variant) succeeds
        updated2 = self.customers.update_customer(
            "BANK00001", "email", "FIRST@EXAMPLE.COM"
        )
        self.assertEqual(updated2["email"], "FIRST@EXAMPLE.COM")
        updated3 = self.customers.update_customer("BANK00001", "mobile", "9111111111")
        self.assertEqual(updated3["mobile"], "9111111111")

        # C10: Duplicate belonging to another customer rejected
        with self.assertRaises(DuplicateRecordError):
            self.customers.update_customer("BANK00001", "email", "second@example.com")
        with self.assertRaises(DuplicateRecordError):
            self.customers.update_customer("BANK00001", "mobile", "9222222222")

        persisted = self.customers.get_customer_by_id("BANK00001")
        self.assertEqual(persisted["mobile"], "9111111111")


class TestAccountManagement(IsolatedBankTestCase):
    """Tests B01-B09: Account creation, lifetime limit, search, closure, and reads."""

    def setUp(self):
        super().setUp()
        self.init_fresh_bank()

    def test_b01_b02_b03_b04_create_account_and_rules(self):
        cust = self.customers.create_customer(
            "Sample Customer", "sample@example.com", "9876543210"
        )
        # B02: Nonexistent/invalid customer
        with self.assertRaises(ValidationError):
            self.accounts.create_account("BADID", "Savings")
        with self.assertRaises(RecordNotFoundError):
            self.accounts.create_account("BANK00099", "Savings")

        # B04: Invalid account type
        with self.assertRaises(ValidationError):
            self.accounts.create_account(cust["customer_id"], "FixedDeposit")

        # B01: Valid creation
        acc = self.accounts.create_account(cust["customer_id"], "Savings")
        self.assertEqual(acc["account_number"], "10000000001")
        self.assertEqual(acc["balance"], 0)
        self.assertEqual(acc["status"], "ACTIVE")

        # B03: Second account rejected while active
        with self.assertRaises(DuplicateRecordError):
            self.accounts.create_account(cust["customer_id"], "Current")

        # B03: Second account still rejected after closure
        self.accounts.close_account(acc["account_number"])
        with self.assertRaises(DuplicateRecordError):
            self.accounts.create_account(cust["customer_id"], "Current")

    def test_b05_b06_b07_b08_b09_search_close_and_closed_reads(self):
        cust, acc = self.create_sample_customer_and_account("Current")
        acc_num = acc["account_number"]

        # B05: Search by account number and customer ID
        self.assertEqual(
            self.accounts.get_account_by_number(acc_num)["account_type"], "Current"
        )
        self.assertEqual(
            self.accounts.get_account_by_customer_id(cust["customer_id"])["account_number"],
            acc_num,
        )
        with self.assertRaises(ValidationError):
            self.accounts.get_account_by_number("123")
        with self.assertRaises(RecordNotFoundError):
            self.accounts.get_account_by_number("99999999999")

        # B07: Positive balance cannot be closed
        self.transactions.deposit(acc_num, 500)
        with self.assertRaises(AccountClosureError):
            self.accounts.close_account(acc_num)
        self.assertEqual(self.accounts.get_account_by_number(acc_num)["status"], "ACTIVE")

        # Withdraw to zero, then close (B06)
        self.transactions.withdraw(acc_num, 500)
        closed = self.accounts.close_account(acc_num)
        self.assertEqual(closed["status"], "CLOSED")
        self.assertEqual(closed["balance"], 0)

        # B08: Already closed cannot be closed again
        with self.assertRaises(AccountClosedError):
            self.accounts.close_account(acc_num)

        # B09: Balance and history remain readable on CLOSED account
        bal_info = self.transactions.check_balance(acc_num)
        self.assertEqual(bal_info["status"], "CLOSED")
        self.assertEqual(bal_info["balance"], 0)
        _, history = self.transactions.get_transaction_history(acc_num)
        self.assertEqual(len(history), 2)


class TestTransactions(IsolatedBankTestCase):
    """Tests T01-T20: Boundaries, invalid inputs, closed accounts, reconciliation, failure safety."""

    def setUp(self):
        super().setUp()
        self.init_fresh_bank()

    def _new_account_with_balance(self, starting_balance: int) -> str:
        idx = len(self.customers.list_customers()) + 1
        cust = self.customers.create_customer(
            f"Customer {chr(64 + idx)}",
            f"cust{idx}@example.com",
            f"98765432{idx:02d}",
        )
        acc = self.accounts.create_account(cust["customer_id"], "Savings")
        acc_num = acc["account_number"]
        remaining = starting_balance
        while remaining > 0:
            chunk = min(remaining, MAX_TRANSACTION_AMOUNT)
            self.transactions.deposit(acc_num, chunk)
            remaining -= chunk
        return acc_num

    def test_t01_to_t05_deposits(self):
        acc0 = self._new_account_with_balance(0)
        t1 = self.transactions.deposit(acc0, "1")  # T01
        self.assertEqual(t1["balance_after_transaction"], 1)

        acc1 = self._new_account_with_balance(0)
        t2 = self.transactions.deposit(acc1, "100000")  # T02
        self.assertEqual(t2["balance_after_transaction"], 100000)

        acc500 = self._new_account_with_balance(500)
        before_count = len(self.transactions.get_transaction_history(acc500)[1])

        # T03, T04, T05 invalid deposits
        for invalid in ["100001", "0", "-100", "500.50", "500.0", "1e3", "abc", "₹500", "1,000", ""]:
            with self.assertRaises(ValidationError):
                self.transactions.deposit(acc500, invalid)

        self.assertEqual(self.transactions.check_balance(acc500)["balance"], 500)
        self.assertEqual(
            len(self.transactions.get_transaction_history(acc500)[1]), before_count
        )

    def test_t06_to_t15_withdrawals(self):
        # T06, T07, T08
        for start, w_amt, expected in [(500, "1", 499), (500, "50", 450), (500, "500", 0), (75, "75", 0)]:
            acc = self._new_account_with_balance(start)
            txn = self.transactions.withdraw(acc, w_amt)
            self.assertEqual(txn["balance_after_transaction"], expected)

        # T10: Overdraft rejected
        acc500 = self._new_account_with_balance(500)
        with self.assertRaises(InsufficientFundsError):
            self.transactions.withdraw(acc500, "501")
        self.assertEqual(self.transactions.check_balance(acc500)["balance"], 500)

        # T11: Withdraw 1 from 0 rejected
        acc0 = self._new_account_with_balance(0)
        with self.assertRaises(InsufficientFundsError):
            self.transactions.withdraw(acc0, "1")

        # T12: Withdraw 100000 from 100000 accepted
        acc100k = self._new_account_with_balance(100000)
        self.assertEqual(
            self.transactions.withdraw(acc100k, "100000")["balance_after_transaction"], 0
        )

        # T13: Withdraw 100001 from 200000 rejected
        acc200k = self._new_account_with_balance(200000)
        with self.assertRaises(ValidationError):
            self.transactions.withdraw(acc200k, "100001")
        self.assertEqual(self.transactions.check_balance(acc200k)["balance"], 200000)

        # T14, T15: Invalid withdrawal amounts rejected
        for invalid in ["0", "-100", "100.50", "100.0", "1e3", "text"]:
            with self.assertRaises(ValidationError):
                self.transactions.withdraw(acc500, invalid)
        self.assertEqual(self.transactions.check_balance(acc500)["balance"], 500)

    def test_t16_t17_t18_t19_closed_nonexistent_and_sequence(self):
        # T16: Closed account transaction rejected
        acc_closed = self._new_account_with_balance(0)
        self.accounts.close_account(acc_closed)
        with self.assertRaises(AccountClosedError):
            self.transactions.deposit(acc_closed, 1)
        with self.assertRaises(AccountClosedError):
            self.transactions.withdraw(acc_closed, 1)

        # T17: Nonexistent / invalid account
        with self.assertRaises(ValidationError):
            self.transactions.deposit("12345", 100)
        with self.assertRaises(RecordNotFoundError):
            self.transactions.withdraw("99999999999", 100)

        # T18 & T19: Multi-step sequence & read-only checks
        acc = self._new_account_with_balance(0)
        t1 = self.transactions.deposit(acc, 1000)
        t2 = self.transactions.withdraw(acc, 400)
        t3 = self.transactions.deposit(acc, 200)
        t4 = self.transactions.withdraw(acc, 800)
        self.assertEqual(
            [t["balance_after_transaction"] for t in (t1, t2, t3, t4)],
            [1000, 600, 800, 0],
        )
        info, history = self.transactions.get_transaction_history(acc)
        self.assertEqual(info["balance"], 0)
        self.assertEqual(len(history), 4)

    def test_t20_simulated_save_failure_leaves_state_unchanged(self):
        acc = self._new_account_with_balance(500)
        with open(self.banking_file, "r", encoding="utf-8") as f:
            before_disk = f.read()

        with patch(
            "modules.storage.atomic_write_json",
            side_effect=StorageError("Simulated disk failure"),
        ):
            with self.assertRaises(StorageError):
                self.transactions.deposit(acc, 200)
            with self.assertRaises(StorageError):
                self.transactions.withdraw(acc, 100)

        # In-memory and on-disk remain unchanged
        self.assertEqual(self.transactions.check_balance(acc)["balance"], 500)
        _, history = self.transactions.get_transaction_history(acc)
        self.assertEqual(len(history), 1)
        with open(self.banking_file, "r", encoding="utf-8") as f:
            after_disk = f.read()
        self.assertEqual(before_disk, after_disk)


class TestReportsAndPersistence(IsolatedBankTestCase):
    """Tests R01-R06, I01-I02, P01-P09, and M01-M02."""

    def setUp(self):
        super().setUp()
        self.init_fresh_bank()

    def test_r01_to_r06_reports_and_export(self):
        # Empty dataset check (R03)
        empty_rep = self.reports.generate_report("customer_accounts", "all")
        self.assertEqual(empty_rep["data"]["total_customers"], 0)

        # Customer without account (R03)
        c_no_acc = self.customers.create_customer(
            "No Account User", "noacc@example.com", "9111111111"
        )
        for rtype in (
            "account_balance",
            "transaction_history",
            "customer_accounts",
            "total_deposits",
            "total_withdrawals",
        ):
            rep = self.reports.generate_report(
                rtype, "individual", "customer_id", c_no_acc["customer_id"]
            )
            self.assertFalse(rep["data"]["has_account"])

        # Customer with account and transactions, then closed (R01, R04)
        c1 = self.customers.create_customer(
            "Sample Customer", "sample@example.com", "9876543210"
        )
        a1 = self.accounts.create_account(c1["customer_id"], "Savings")
        self.transactions.deposit(a1["account_number"], 5000)
        self.transactions.withdraw(a1["account_number"], 5000)
        self.accounts.close_account(a1["account_number"])

        # R01: Lookup by customer ID and account number give same customer/account
        by_cid = self.reports.generate_report(
            "total_deposits", "individual", "customer_id", c1["customer_id"]
        )
        by_acc = self.reports.generate_report(
            "total_deposits", "individual", "account_number", a1["account_number"]
        )
        self.assertEqual(by_cid["data"]["total_deposits"], 5000)
        self.assertEqual(by_acc["data"]["total_deposits"], 5000)

        # R02 & R04: Consolidated reports include closed account history
        all_bal = self.reports.generate_report("account_balance", "all")
        self.assertEqual(all_bal["data"]["total_accounts"], 1)
        self.assertEqual(all_bal["data"]["accounts"][0]["balance"], 0)
        self.assertEqual(
            self.reports.generate_report("total_withdrawals", "all")["data"]["total_withdrawals"],
            5000,
        )

        # R05: Export each report as JSON and verify no secrets
        for rtype in (
            "account_balance",
            "transaction_history",
            "customer_accounts",
            "total_deposits",
            "total_withdrawals",
        ):
            payload = self.reports.generate_report(rtype, "all")
            path = self.reports.export_report(payload)
            self.assertTrue(os.path.exists(path))
            with open(path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            self.assertEqual(loaded["report_type"], rtype)
            self.assertNotIn("password_hash", json.dumps(loaded))

        # R06: Export failure does not mutate banking data
        with open(self.banking_file, "r", encoding="utf-8") as f:
            before_bank = f.read()
        with patch(
            "modules.reports.atomic_write_json",
            side_effect=StorageError("Export permission denied"),
        ):
            with self.assertRaises(StorageError):
                self.reports.export_report(all_bal)
        with open(self.banking_file, "r", encoding="utf-8") as f:
            self.assertEqual(before_bank, f.read())

    def test_p01_p02_i01_p07_p09_restart_persistence(self):
        c1 = self.customers.create_customer(
            "Sample Customer", "sample@example.com", "9876543210"
        )
        a1 = self.accounts.create_account(c1["customer_id"], "Savings")
        self.transactions.deposit(a1["account_number"], 5000)
        self.transactions.withdraw(a1["account_number"], 1200)
        rep = self.reports.generate_report("total_deposits", "all")
        exp_path = self.reports.export_report(rep)

        # Simulate full restart
        storage2 = StorageManager(self.banking_file)
        storage2.load_data()
        cust2 = CustomerManager(storage2)
        acc2 = AccountManager(storage2)
        txn2 = TransactionManager(storage2)

        self.assertEqual(txn2.check_balance(a1["account_number"])["balance"], 3800)
        c2 = cust2.create_customer("Next User", "next@example.com", "9888888888")
        self.assertEqual(c2["customer_id"], "BANK00002")  # I01
        a2 = acc2.create_account(c2["customer_id"], "Current")
        self.assertEqual(a2["account_number"], "10000000002")  # I01

        # P02: Update and close persist
        cust2.update_customer(c1["customer_id"], "name", "Sample Updated")
        txn2.withdraw(a1["account_number"], 3800)
        acc2.close_account(a1["account_number"])

        storage3 = StorageManager(self.banking_file)
        storage3.load_data()
        self.assertEqual(
            CustomerManager(storage3).get_customer_by_id("BANK00001")["name"],
            "Sample Updated",
        )
        self.assertEqual(
            AccountManager(storage3).get_account_by_number("10000000001")["status"],
            "CLOSED",
        )
        # P09: Exported report remains readable
        with open(exp_path, "r", encoding="utf-8") as f:
            self.assertEqual(json.load(f)["data"]["total_deposits"], 5000)

    def test_p03_p04_p05_p06_corruption_missing_and_replace_failures(self):
        # P03: Malformed JSON not overwritten
        with open(self.banking_file, "w", encoding="utf-8") as f:
            f.write("{broken json")
        with self.assertRaises(DataIntegrityError):
            StorageManager(self.banking_file).load_data()
        with open(self.banking_file, "r", encoding="utf-8") as f:
            self.assertEqual(f.read(), "{broken json")

        # P04: Incomplete installation (banking exists, admin missing)
        self.storage.initialize_empty()
        os.remove(self.admin_file)
        cli = BankingCLI(base_dir=self.base_dir)
        self.assertFalse(cli.initialize_or_load())
        self.assertTrue(os.path.exists(self.banking_file))
        self.assertFalse(os.path.exists(self.admin_file))

        # Restore admin, test P05 invalid schema / orphan / wrong balance
        self.auth.create_admin("admin", "Pass123", "Pass123")
        bad_datasets = [
            {"customers": [], "accounts": []},  # missing key
            {
                "customers": [],
                "accounts": [
                    {
                        "account_number": "10000000001",
                        "customer_id": "BANK00001",
                        "account_type": "Savings",
                        "balance": 0,
                        "status": "ACTIVE",
                    }
                ],
                "transactions": [],
            },  # orphan account
            {
                "customers": [
                    {
                        "customer_id": "BANK00001",
                        "name": "Test User",
                        "email": "test@example.com",
                        "mobile": "9876543210",
                    }
                ],
                "accounts": [
                    {
                        "account_number": "10000000001",
                        "customer_id": "BANK00001",
                        "account_type": "Savings",
                        "balance": 500,  # balance without deposit transaction
                        "status": "ACTIVE",
                    }
                ],
                "transactions": [],
            },
        ]
        for ds in bad_datasets:
            with open(self.banking_file, "w", encoding="utf-8") as f:
                json.dump(ds, f)
            with self.assertRaises(DataIntegrityError):
                StorageManager(self.banking_file).load_data()

        # P06: Simulated os.replace failure preserves original file
        self.storage.initialize_empty()
        self.customers.create_customer("Test User", "test@example.com", "9876543210")
        with open(self.banking_file, "r", encoding="utf-8") as f:
            before = f.read()
        with patch("modules.storage.os.replace", side_effect=OSError("Replace failed")):
            with self.assertRaises(StorageError):
                self.customers.create_customer("Two", "two@example.com", "9876543211")
        with open(self.banking_file, "r", encoding="utf-8") as f:
            self.assertEqual(before, f.read())
        self.assertEqual(len(self.customers.list_customers()), 1)

    def test_i02_exhausted_id_sequence_rejected(self):
        # Seed dataset with BANK99999, 99999999999, TXN99999
        seeded = {
            "customers": [
                {
                    "customer_id": "BANK99999",
                    "name": "Max Customer",
                    "email": "max@example.com",
                    "mobile": "9999999999",
                }
            ],
            "accounts": [
                {
                    "account_number": "99999999999",
                    "customer_id": "BANK99999",
                    "account_type": "Savings",
                    "balance": 0,
                    "status": "ACTIVE",
                }
            ],
            "transactions": [
                {
                    "transaction_id": "TXN99999",
                    "account_number": "99999999999",
                    "transaction_type": "DEPOSIT",
                    "amount": 100,
                    "date": "2026-12-12 10:00:00",
                    "balance_after_transaction": 100,
                },
                {
                    "transaction_id": "TXN99998",
                    "account_number": "99999999999",
                    "transaction_type": "WITHDRAWAL",
                    "amount": 100,
                    "date": "2026-12-12 10:01:00",
                    "balance_after_transaction": 0,
                },
            ],
        }
        # Note: TXN99998 after TXN99999 is valid sequential order in list; balance reconciles to 0
        self.storage.commit_candidate(seeded)

        with self.assertRaises(IdentifierExhaustedError):
            self.customers.create_customer("Overflow", "over@example.com", "9888888888")
        with self.assertRaises(IdentifierExhaustedError):
            self.transactions.deposit("99999999999", 50)

        # Also check account max exhaustion directly
        with self.assertRaises(IdentifierExhaustedError):
            AccountManager._generate_next_account_number(seeded["accounts"])


class TestEndToEndDemoAndWorkingDir(IsolatedBankTestCase):
    """Tests Section 11.4 end-to-end demo scenario, M01-M02 menu resilience, and P08 different CWD."""

    def test_p08_different_working_directory_uses_project_data(self):
        # Launch main.py from parent directory (or temp cwd) and exit at first setup
        # Verify by running a small python snippet from another CWD checking BankingCLI default base_dir
        main_path = os.path.join(PROJECT_ROOT, "main.py")
        proc = subprocess.run(
            [
                sys.executable,
                "-c",
                "import main, os; cli = main.BankingCLI(); print(cli.base_dir)",
            ],
            cwd=self.base_dir,
            env={**os.environ, "PYTHONPATH": PROJECT_ROOT},
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertEqual(proc.stdout.strip(), os.path.abspath(PROJECT_ROOT))
        self.assertTrue(os.path.exists(main_path))

    def test_subprocess_piped_stdin_and_eof_exit(self):
        # Verify real subprocess startup, setup, login, and clean EOF handling in isolated temp dir
        script = (
            f"import sys; sys.path.insert(0, {PROJECT_ROOT!r}); "
            f"from main import BankingCLI; sys.exit(BankingCLI({self.base_dir!r}).run())"
        )
        proc = subprocess.run(
            [sys.executable, "-c", script],
            input="admin\nPass123\nPass123\n1\nadmin\nPass123\n6\n",
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0)
        self.assertIn("Login successful", proc.stdout)
        self.assertIn("Exiting application. Goodbye!", proc.stdout)

        # Verify clean EOF exit without traceback
        proc_eof = subprocess.run(
            [sys.executable, "-c", script],
            input="",
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc_eof.returncode, 0)
        self.assertIn("Session interrupted", proc_eof.stdout)

    def test_section_11_4_full_cli_demonstration_and_m01_m02(self):
        # Run full demonstration scenario through BankingCLI menus (including invalid menu choices)
        cli = BankingCLI(base_dir=self.base_dir)
        scripted_inputs = iter(
            [
                # 1. First-run setup + login
                "admin",
                "AdminPass1",
                "AdminPass1",
                "badchoice",  # M01 invalid menu input
                "1",          # Login
                "admin",
                "AdminPass1",
                # 2. Create Sample Customer + Savings Account
                "1",          # Customer Management
                "1",          # Create Customer
                "Sample Customer",
                "sample@example.com",
                "9876543210",
                "1",          # Create Customer (step 6: invalid email test)
                "Bad Email User",
                "invalid-email",
                "9876543211",
                "5",          # Back to Main Menu
                "2",          # Account Management
                "1",          # Create Account
                "BANK00001",
                "1",          # Savings
                "5",          # Back to Main Menu
                # 3. Deposit 5000
                "3",          # Transaction Management
                "1",          # Deposit
                "10000000001",
                "5000",
                # 4. Withdraw 1200
                "2",          # Withdraw
                "10000000001",
                "1200",
                # 5. Attempt withdrawal 4000 (reject)
                "2",
                "10000000001",
                "4000",
                # 6. Attempt decimal deposit (reject)
                "1",
                "10000000001",
                "100.50",
                # 7. View balance & history
                "3",          # Check Balance
                "10000000001",
                "4",          # Transaction History
                "10000000001",
                "5",          # Back to Main Menu
                # 8. Attempt close (reject non-zero)
                "2",          # Account Management
                "4",          # Close Account
                "10000000001",
                "5",          # Back to Main Menu
                # 9. Withdraw remaining 3800, then close
                "3",
                "2",
                "10000000001",
                "3800",
                "5",
                "2",
                "4",
                "10000000001",
                "5",
                # 10. Attempt deposit on CLOSED account, check history still available
                "3",
                "1",
                "10000000001",
                "100",
                "4",
                "10000000001",
                "5",
                # 11. Generate & export individual and consolidated reports, then logout & exit
                "4",          # Reports
                "4",          # Total Deposits Report
                "1",          # Individual
                "1",          # By Customer ID
                "BANK00001",
                "yes",        # Export JSON
                "3",          # Back from scope
                "5",          # Total Withdrawals Report
                "2",          # All Customers
                "yes",        # Export JSON
                "3",          # Back from scope
                "6",          # Back to Main Menu
                "5",          # Logout
                "2",          # Exit from Login
            ]
        )

        with patch("builtins.input", lambda _: next(scripted_inputs)), patch(
            "main.prompt_password", lambda _: next(scripted_inputs)
        ):
            exit_code = cli.run()

        self.assertEqual(exit_code, 0)

        # Restart and verify persistence + exported files
        cli_restarted = BankingCLI(base_dir=self.base_dir)
        self.assertTrue(cli_restarted.initialize_or_load())
        acc = cli_restarted.accounts.get_account_by_number("10000000001")
        self.assertEqual(acc["status"], "CLOSED")
        self.assertEqual(acc["balance"], 0)
        _, txns = cli_restarted.transactions.get_transaction_history("10000000001")
        self.assertEqual(len(txns), 3)
        exported_files = os.listdir(self.reports_dir)
        self.assertEqual(len(exported_files), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
