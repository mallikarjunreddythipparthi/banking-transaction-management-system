"""Console entry point for the Banking & Transaction Management System."""

import getpass
import os
import sys

from modules.accounts import AccountManager
from modules.auth import MAX_LOGIN_ATTEMPTS, AuthManager
from modules.customers import CustomerManager
from modules.exceptions import BankingError
from modules.reports import ReportManager
from modules.storage import StorageManager
from modules.transactions import TransactionManager
from modules.validators import validate_menu_choice

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _supports_rupee_symbol() -> bool:
    """Check whether stdout encoding can encode the rupee symbol without error."""
    encoding = sys.stdout.encoding or "utf-8"
    try:
        "\u20b9".encode(encoding)
        return True
    except (LookupError, UnicodeEncodeError):
        return False


def format_currency(amount: int) -> str:
    """Format an integer rupee amount with ₹ or an INR fallback."""
    prefix = "\u20b9" if _supports_rupee_symbol() else "INR "
    return f"{prefix}{amount:,}"


def prompt_input(prompt: str) -> str:
    """Read a line from stdin."""
    return input(prompt)


def prompt_password(prompt: str) -> str:
    """Read a password without echo in interactive terminals."""
    if sys.stdin is not None and sys.stdin.isatty():
        return getpass.getpass(prompt)
    return input(prompt)


def prompt_menu_choice(valid_choices: tuple[str, ...]) -> str:
    """Prompt repeatedly until the user enters one of the valid menu choices."""
    while True:
        raw = prompt_input("Enter your choice: ")
        try:
            return validate_menu_choice(raw, valid_choices)
        except BankingError as exc:
            print(f"[Error] {exc}")


def print_header(title: str) -> None:
    """Print a consistent section header."""
    print("\n" + "=" * 64)
    print(title)
    print("=" * 64)


def print_customer_table(customers: list[dict]) -> None:
    """Print a formatted table of customer records."""
    if not customers:
        print("No customer records found.")
        return
    print(
        f"{'Customer ID':<12} {'Name':<24} {'Email':<28} {'Mobile':<12}"
    )
    print("-" * 78)
    for c in customers:
        print(
            f"{c['customer_id']:<12} {c['name']:<24} {c['email']:<28} {c['mobile']:<12}"
        )


def print_account_table(accounts: list[dict]) -> None:
    """Print a formatted table of account records."""
    if not accounts:
        print("No account records found.")
        return
    print(
        f"{'Account No':<14} {'Customer ID':<13} {'Type':<10} {'Balance':>14} {'Status':<8}"
    )
    print("-" * 64)
    for a in accounts:
        bal_str = format_currency(a["balance"])
        print(
            f"{a['account_number']:<14} {a['customer_id']:<13} "
            f"{a['account_type']:<10} {bal_str:>14} {a['status']:<8}"
        )


def print_transaction_table(transactions: list[dict]) -> None:
    """Print a formatted table of transaction records."""
    if not transactions:
        print("No transactions recorded.")
        return
    print(
        f"{'Txn ID':<10} {'Account No':<13} {'Type':<12} {'Amount':>12} "
        f"{'Balance After':>14} {'Date':<20}"
    )
    print("-" * 85)
    for t in transactions:
        amt_str = format_currency(t["amount"])
        bal_str = format_currency(t["balance_after_transaction"])
        print(
            f"{t['transaction_id']:<10} {t['account_number']:<13} "
            f"{t['transaction_type']:<12} {amt_str:>12} {bal_str:>14} {t['date']:<20}"
        )


class BankingCLI:
    """Interactive console application for the Banking & Transaction Management System."""

    def __init__(self, base_dir: str = BASE_DIR):
        self.base_dir = os.path.abspath(base_dir)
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

    def initialize_or_load(self) -> bool:
        """Handle fresh first-run setup or validate and load existing files."""
        admin_exists = self.auth.exists()
        data_exists = self.storage.exists()

        if not admin_exists and not data_exists:
            return self._first_launch_setup()

        if admin_exists != data_exists:
            present = self.admin_file if admin_exists else self.banking_file
            missing = self.banking_file if admin_exists else self.admin_file
            print_header("INCOMPLETE INSTALLATION DETECTED")
            print(f"[Error] Found '{present}', but '{missing}' is missing.")
            print(
                "To protect existing records, the system will NOT recreate or overwrite files."
            )
            print(
                "Recovery: Restore the missing file from a known-good backup, "
                "or run the application in a separate clean directory."
            )
            return False

        try:
            self.auth.load_admin()
            self.storage.load_data()
            return True
        except BankingError as exc:
            print_header("DATA OR CREDENTIAL INTEGRITY ERROR")
            print(f"[Error] {exc}")
            print(
                "The application stopped safely without modifying existing files. "
                "Restore a valid backup or start in a separate clean directory."
            )
            return False

    def _first_launch_setup(self) -> bool:
        """Create initial administrator credentials and empty banking store on fresh launch."""
        print_header("FIRST-LAUNCH ADMINISTRATOR SETUP")
        print("No existing bank data or administrator credentials found.")
        print("Create the single local administrator account to initialize the system.")

        while True:
            username = prompt_input("Set Administrator Username: ")
            password = prompt_password("Set Administrator Password: ")
            confirm = prompt_password("Confirm Administrator Password: ")

            try:
                os.makedirs(self.data_dir, exist_ok=True)
                self.auth.create_admin(username, password, confirm)
            except BankingError as exc:
                print(f"[Error] {exc} Please try again.")
                continue

            try:
                self.storage.initialize_empty()
            except BankingError as exc:
                # Roll back newly created admin.json only because both files were absent prior to setup.
                if os.path.exists(self.admin_file):
                    try:
                        os.remove(self.admin_file)
                    except OSError:
                        pass
                print(f"[Error] Failed to initialize banking data: {exc}")
                return False

            print(
                "\n[Success] Administrator credentials and empty banking store initialized."
            )
            print("Please log in with your new credentials to continue.")
            return True

    def run(self) -> int:
        """Start the application lifecycle: initialize, authenticate, and run menus."""
        try:
            if not self.initialize_or_load():
                return 1

            while True:
                print_header("BANKING & TRANSACTION MANAGEMENT SYSTEM - LOGIN")
                print("1. Login")
                print("2. Exit")
                choice = prompt_menu_choice(("1", "2"))
                if choice == "2":
                    print("Exiting application. Goodbye!")
                    return 0

                if self._login_session():
                    should_exit = self._admin_main_menu()
                    if should_exit:
                        print("Exiting application. Goodbye!")
                        return 0
                else:
                    return 1
        except (KeyboardInterrupt, EOFError):
            print("\nSession interrupted. Exiting cleanly without unsaved changes.")
            return 0

    def _login_session(self) -> bool:
        """Allow up to MAX_LOGIN_ATTEMPTS consecutive failed attempts."""
        attempts = 0
        while attempts < MAX_LOGIN_ATTEMPTS:
            username = prompt_input("Username: ")
            password = prompt_password("Password: ")
            try:
                if self.auth.verify_login(username, password):
                    print("\n[Success] Login successful. Welcome, Administrator.")
                    return True
            except BankingError as exc:
                print(f"[Error] {exc}")
                return False

            attempts += 1
            remaining = MAX_LOGIN_ATTEMPTS - attempts
            print("[Error] Invalid username or password.")
            if remaining > 0:
                print(f"{remaining} attempt(s) remaining.")
            else:
                print(
                    "Maximum consecutive failed login attempts (3) reached. Application terminated."
                )
        return False

    def _admin_main_menu(self) -> bool:
        """Display Admin Main Menu. Return True to exit app, False to logout."""
        while True:
            print_header("BANKING & TRANSACTION MANAGEMENT SYSTEM\nLogged in as: Administrator")
            print("1. Customer Management")
            print("2. Account Management")
            print("3. Transaction Management")
            print("4. Reports")
            print("5. Logout")
            print("6. Exit")

            choice = prompt_menu_choice(("1", "2", "3", "4", "5", "6"))
            if choice == "1":
                self._customer_menu()
            elif choice == "2":
                self._account_menu()
            elif choice == "3":
                self._transaction_menu()
            elif choice == "4":
                self._reports_menu()
            elif choice == "5":
                print("Logged out successfully.")
                return False
            elif choice == "6":
                return True

    def _customer_menu(self) -> None:
        while True:
            print_header("CUSTOMER MANAGEMENT")
            print("1. Create Customer")
            print("2. View All Customers")
            print("3. Search Customer")
            print("4. Update Customer")
            print("5. Back to Main Menu")

            choice = prompt_menu_choice(("1", "2", "3", "4", "5"))
            if choice == "1":
                self._handle_create_customer()
            elif choice == "2":
                print_header("ALL CUSTOMERS")
                print_customer_table(self.customers.list_customers())
            elif choice == "3":
                self._handle_search_customer()
            elif choice == "4":
                self._handle_update_customer()
            elif choice == "5":
                return

    def _handle_create_customer(self) -> None:
        print_header("CREATE CUSTOMER")
        name = prompt_input("Enter Full Name (letters and spaces): ")
        email = prompt_input("Enter Email: ")
        mobile = prompt_input("Enter 10-digit Mobile (starts with 6-9): ")
        try:
            created = self.customers.create_customer(name, email, mobile)
            print("\n[Success] Customer created successfully:")
            print_customer_table([created])
        except BankingError as exc:
            print(f"[Error] {exc}")

    def _handle_search_customer(self) -> None:
        while True:
            print_header("SEARCH CUSTOMER")
            print("1. Search by Customer ID")
            print("2. Search by Name")
            print("3. Search by Email")
            print("4. Search by Mobile")
            print("5. Back")

            choice = prompt_menu_choice(("1", "2", "3", "4", "5"))
            if choice == "5":
                return

            field_map = {
                "1": ("customer_id", "Enter Customer ID (e.g., BANK00001): "),
                "2": ("name", "Enter Name (or part of name): "),
                "3": ("email", "Enter Email: "),
                "4": ("mobile", "Enter 10-digit Mobile: "),
            }
            search_by, prompt_text = field_map[choice]
            query = prompt_input(prompt_text)
            try:
                matches = self.customers.search_customers(search_by, query)
                print()
                if matches:
                    print_customer_table(matches)
                else:
                    print("No matching customers found.")
            except BankingError as exc:
                print(f"[Error] {exc}")

    def _handle_update_customer(self) -> None:
        print_header("UPDATE CUSTOMER")
        cid = prompt_input("Enter Customer ID to update (e.g., BANK00001): ")
        try:
            current = self.customers.get_customer_by_id(cid)
        except BankingError as exc:
            print(f"[Error] {exc}")
            return

        while True:
            print("\nCurrent Customer Details:")
            print_customer_table([current])
            print("\nSelect field to update:")
            print("1. Name")
            print("2. Email")
            print("3. Mobile")
            print("4. Back")

            choice = prompt_menu_choice(("1", "2", "3", "4"))
            if choice == "4":
                return

            field_map = {
                "1": ("name", "Enter New Name: "),
                "2": ("email", "Enter New Email: "),
                "3": ("mobile", "Enter New 10-digit Mobile: "),
            }
            field, prompt_text = field_map[choice]
            new_val = prompt_input(prompt_text)
            try:
                current = self.customers.update_customer(
                    current["customer_id"], field, new_val
                )
                print(f"\n[Success] Customer '{current['customer_id']}' updated.")
            except BankingError as exc:
                print(f"[Error] {exc}")

    def _account_menu(self) -> None:
        while True:
            print_header("ACCOUNT MANAGEMENT")
            print("1. Create Account")
            print("2. View All Accounts")
            print("3. Search Account")
            print("4. Close Account")
            print("5. Back to Main Menu")

            choice = prompt_menu_choice(("1", "2", "3", "4", "5"))
            if choice == "1":
                self._handle_create_account()
            elif choice == "2":
                print_header("ALL ACCOUNTS")
                print_account_table(self.accounts.list_accounts())
            elif choice == "3":
                self._handle_search_account()
            elif choice == "4":
                self._handle_close_account()
            elif choice == "5":
                return

    def _handle_create_account(self) -> None:
        print_header("CREATE ACCOUNT")
        cid = prompt_input("Enter Existing Customer ID (e.g., BANK00001): ")
        print("Select Account Type:")
        print("1. Savings")
        print("2. Current")
        print("3. Back")
        type_choice = prompt_menu_choice(("1", "2", "3"))
        if type_choice == "3":
            return

        account_type = "Savings" if type_choice == "1" else "Current"
        try:
            created = self.accounts.create_account(cid, account_type)
            print("\n[Success] Account created with opening balance " + format_currency(0) + ":")
            print_account_table([created])
        except BankingError as exc:
            print(f"[Error] {exc}")

    def _handle_search_account(self) -> None:
        while True:
            print_header("SEARCH ACCOUNT")
            print("1. Search by Account Number")
            print("2. Search by Customer ID")
            print("3. Back")

            choice = prompt_menu_choice(("1", "2", "3"))
            if choice == "3":
                return

            try:
                if choice == "1":
                    acc_num = prompt_input("Enter 11-digit Account Number: ")
                    account = self.accounts.get_account_by_number(acc_num)
                else:
                    cid = prompt_input("Enter Customer ID (e.g., BANK00001): ")
                    account = self.accounts.get_account_by_customer_id(cid)
                print()
                print_account_table([account])
            except BankingError as exc:
                print(f"[Error] {exc}")

    def _handle_close_account(self) -> None:
        print_header("CLOSE ACCOUNT")
        acc_num = prompt_input("Enter 11-digit Account Number to close: ")
        try:
            closed = self.accounts.close_account(acc_num)
            print(f"\n[Success] Account '{closed['account_number']}' is now CLOSED.")
            print_account_table([closed])
        except BankingError as exc:
            print(f"[Error] {exc}")

    def _transaction_menu(self) -> None:
        while True:
            print_header("TRANSACTION MANAGEMENT")
            print("1. Deposit")
            print("2. Withdraw")
            print("3. Check Balance")
            print("4. Transaction History")
            print("5. Back to Main Menu")

            choice = prompt_menu_choice(("1", "2", "3", "4", "5"))
            if choice == "1":
                self._handle_deposit_or_withdraw("DEPOSIT")
            elif choice == "2":
                self._handle_deposit_or_withdraw("WITHDRAWAL")
            elif choice == "3":
                self._handle_check_balance()
            elif choice == "4":
                self._handle_transaction_history()
            elif choice == "5":
                return

    def _handle_deposit_or_withdraw(self, mode: str) -> None:
        print_header("DEPOSIT" if mode == "DEPOSIT" else "WITHDRAW")
        acc_num = prompt_input("Enter 11-digit Account Number: ")
        raw_amount = prompt_input(
            "Enter Whole-Rupee Amount (1 to 100000): "
        )
        try:
            if mode == "DEPOSIT":
                txn = self.transactions.deposit(acc_num, raw_amount)
            else:
                txn = self.transactions.withdraw(acc_num, raw_amount)
            print(
                f"\n[Success] {txn['transaction_type']} completed | "
                f"Transaction ID: {txn['transaction_id']} | "
                f"Amount: {format_currency(txn['amount'])} | "
                f"Updated Balance: {format_currency(txn['balance_after_transaction'])}"
            )
        except BankingError as exc:
            print(f"[Error] {exc}")

    def _handle_check_balance(self) -> None:
        print_header("CHECK BALANCE")
        acc_num = prompt_input("Enter 11-digit Account Number: ")
        try:
            account = self.transactions.check_balance(acc_num)
            print()
            print_account_table([account])
        except BankingError as exc:
            print(f"[Error] {exc}")

    def _handle_transaction_history(self) -> None:
        print_header("TRANSACTION HISTORY")
        acc_num = prompt_input("Enter 11-digit Account Number: ")
        try:
            account, history = self.transactions.get_transaction_history(acc_num)
            print(
                f"\nAccount: {account['account_number']} | "
                f"Status: {account['status']} | "
                f"Current Balance: {format_currency(account['balance'])}"
            )
            print_transaction_table(history)
        except BankingError as exc:
            print(f"[Error] {exc}")

    def _reports_menu(self) -> None:
        report_choices = {
            "1": "account_balance",
            "2": "transaction_history",
            "3": "customer_accounts",
            "4": "total_deposits",
            "5": "total_withdrawals",
        }
        while True:
            print_header("REPORTS")
            print("1. Account Balance Report")
            print("2. Transaction History Report")
            print("3. Customer Accounts Report")
            print("4. Total Deposits Report")
            print("5. Total Withdrawals Report")
            print("6. Back to Main Menu")

            choice = prompt_menu_choice(("1", "2", "3", "4", "5", "6"))
            if choice == "6":
                return

            self._run_report_flow(report_choices[choice])

    def _run_report_flow(self, report_type: str) -> None:
        while True:
            print_header("REPORT SCOPE")
            print("1. Individual Customer")
            print("2. All Customers")
            print("3. Back")

            scope_choice = prompt_menu_choice(("1", "2", "3"))
            if scope_choice == "3":
                return

            try:
                if scope_choice == "1":
                    print("\nLookup Individual Customer By:")
                    print("1. Customer ID")
                    print("2. Account Number")
                    print("3. Back")
                    lookup_choice = prompt_menu_choice(("1", "2", "3"))
                    if lookup_choice == "3":
                        continue

                    if lookup_choice == "1":
                        lookup_by = "customer_id"
                        identifier = prompt_input("Enter Customer ID (e.g., BANK00001): ")
                    else:
                        lookup_by = "account_number"
                        identifier = prompt_input("Enter 11-digit Account Number: ")

                    report_payload = self.reports.generate_report(
                        report_type, "individual", lookup_by, identifier
                    )
                else:
                    report_payload = self.reports.generate_report(
                        report_type, "all"
                    )
            except BankingError as exc:
                print(f"[Error] {exc}")
                continue

            self._display_report(report_payload)
            self._offer_report_export(report_payload)

    def _display_report(self, report: dict) -> None:
        print_header(f"{report['report_title'].upper()} ({report['scope']})")
        print(f"Generated At: {report['generated_at']}")
        if report["lookup_identifier"]:
            print(
                f"Lookup ({report['lookup_by']}): {report['lookup_identifier']}"
            )
        print()

        rtype = report["report_type"]
        data = report["data"]

        if report["scope"] == "Individual Customer":
            self._display_individual_report(rtype, data)
        else:
            self._display_consolidated_report(rtype, data)

    @staticmethod
    def _display_individual_report(rtype: str, data: dict) -> None:
        if rtype == "account_balance":
            print(f"Customer: {data['customer_id']} - {data['customer_name']}")
            if not data["has_account"]:
                print("This registered customer does not have an account.")
            else:
                print_account_table([data["account"]])
        elif rtype == "transaction_history":
            print(f"Customer: {data['customer_id']} - {data['customer_name']}")
            if not data["has_account"]:
                print("This registered customer does not have an account or transactions.")
            else:
                print(
                    f"Account: {data['account_number']} | Status: {data['account_status']} | "
                    f"Transactions: {data['transaction_count']}"
                )
                print_transaction_table(data["transactions"])
        elif rtype == "customer_accounts":
            print_customer_table([data["customer"]])
            print()
            if not data["has_account"]:
                print("Associated Account: None (customer has not opened an account).")
            else:
                print("Associated Account:")
                print_account_table([data["account"]])
        elif rtype == "total_deposits":
            print(f"Customer: {data['customer_id']} - {data['customer_name']}")
            if not data["has_account"]:
                print("This registered customer does not have an account.")
            else:
                print(f"Account: {data['account_number']} ({data['account_status']})")
            print(f"Successful Deposits Count: {data['deposit_count']}")
            print(f"Total Deposits: {format_currency(data['total_deposits'])}")
        elif rtype == "total_withdrawals":
            print(f"Customer: {data['customer_id']} - {data['customer_name']}")
            if not data["has_account"]:
                print("This registered customer does not have an account.")
            else:
                print(f"Account: {data['account_number']} ({data['account_status']})")
            print(f"Successful Withdrawals Count: {data['withdrawal_count']}")
            print(
                f"Total Withdrawals: {format_currency(data['total_withdrawals'])}"
            )

    @staticmethod
    def _display_consolidated_report(rtype: str, data: dict) -> None:
        if rtype == "account_balance":
            print(f"Total Accounts: {data['total_accounts']}")
            print_account_table(data["accounts"])
        elif rtype == "transaction_history":
            print(f"Total Transactions: {data['transaction_count']}")
            print_transaction_table(data["transactions"])
        elif rtype == "customer_accounts":
            print(f"Total Customers: {data['total_customers']}")
            if not data["records"]:
                print("No customers registered.")
                return
            print(
                f"{'Customer ID':<12} {'Name':<22} {'Account No':<13} "
                f"{'Type':<9} {'Balance':>12} {'Status':<8}"
            )
            print("-" * 80)
            for item in data["records"]:
                c = item["customer"]
                a = item["account"]
                if a is None:
                    print(
                        f"{c['customer_id']:<12} {c['name']:<22} {'No Account':<13} "
                        f"{'-':<9} {'-':>12} {'-':<8}"
                    )
                else:
                    print(
                        f"{c['customer_id']:<12} {c['name']:<22} {a['account_number']:<13} "
                        f"{a['account_type']:<9} {format_currency(a['balance']):>12} {a['status']:<8}"
                    )
        elif rtype == "total_deposits":
            print(f"Total Successful Deposits Count: {data['deposit_count']}")
            print(f"Total Deposits Amount: {format_currency(data['total_deposits'])}")
        elif rtype == "total_withdrawals":
            print(
                f"Total Successful Withdrawals Count: {data['withdrawal_count']}"
            )
            print(
                f"Total Withdrawals Amount: {format_currency(data['total_withdrawals'])}"
            )

    def _offer_report_export(self, report_payload: dict) -> None:
        while True:
            answer = prompt_input("\nExport this report as JSON? (yes/no): ").strip().lower()
            if answer in ("n", "no"):
                return
            if answer in ("y", "yes"):
                try:
                    exported_path = self.reports.export_report(report_payload)
                    print(f"[Success] Report exported to: {exported_path}")
                except BankingError as exc:
                    print(f"[Error] Report export failed: {exc}")
                return
            print("[Error] Please enter 'yes' or 'no'.")


def main() -> int:
    """Application entry point."""
    cli = BankingCLI()
    return cli.run()


if __name__ == "__main__":
    sys.exit(main())
