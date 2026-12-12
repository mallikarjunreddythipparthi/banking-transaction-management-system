# Project Design Documentation — Banking & Transaction Management System

## 1. Architecture & Module Responsibilities

The application follows a layered modular structure inside `modules/`, coordinated by `BankingCLI` in `main.py`:

| File | Class / Purpose | Key Responsibilities & Methods |
|---|---|---|
| `main.py` | `BankingCLI`, formatting helpers | Resolves project-relative paths (`BASE_DIR`), handles first-launch setup, enforces login before admin menus, loops through numbered menus, formats tables/currency (`₹` or `INR ` fallback), handles `KeyboardInterrupt`/`EOFError`. |
| `modules/exceptions.py` | `BankingError` hierarchy | Lightweight custom exceptions: `ValidationError`, `DuplicateRecordError`, `RecordNotFoundError`, `AccountClosedError`, `InsufficientFundsError`, `AccountClosureError`, `IdentifierExhaustedError`, `DataIntegrityError`, `StorageError`, `AuthenticationError`. |
| `modules/validators.py` | Stateless validation functions | Centralizes `MAX_TRANSACTION_AMOUNT = 100000` and regex patterns (`re.fullmatch`) for Customer ID, Account Number, Transaction ID, Name, Email, Mobile, Amount, Timestamp, and Menu Choice; enforces `is_strict_int` (rejects `bool` and `float`). |
| `modules/storage.py` | `StorageManager`, `atomic_write_json` | Loads `data/banking_data.json`, validates complete schema/uniqueness/links/reconciliation (`load_data`, `validate_dataset`), clones candidate copies (`get_candidate_copy`), and writes safely via temp file + `os.replace` (`commit_candidate`). |
| `modules/auth.py` | `AuthManager` | Creates initial admin credentials (`create_admin`) with 16-byte `secrets` salt and 200,000-iteration PBKDF2-HMAC-SHA256 hash; loads/validates `data/admin.json` (`load_admin`); verifies login (`verify_login`) using `secrets.compare_digest`. |
| `modules/customers.py` | `CustomerManager` | `create_customer`, `list_customers`, `get_customer_by_id`, `search_customers` (by ID, name substring, email, mobile), `update_customer` (excluding self in duplicate checks). |
| `modules/accounts.py` | `AccountManager` | `create_account` (existing customer, 1 lifetime account, ₹0 balance, `ACTIVE`), `list_accounts`, `get_account_by_number`, `get_account_by_customer_id`, `close_account` (only at `balance == 0`). |
| `modules/transactions.py` | `TransactionManager` | `deposit`, `withdraw` (via shared `_execute_transaction` helper), `check_balance`, `get_transaction_history`. |
| `modules/reports.py` | `ReportManager` | `generate_report` for all 5 report types in `individual` or `all` scope; `export_report` to unique timestamped JSON files in `reports/`. |

---

## 2. Data Relationship (ER) Diagram

```text
+----------------------+          0..1   +-----------------------+          0..*   +---------------------------+
|      CUSTOMER        |-----------------|        ACCOUNT        |-----------------|        TRANSACTION        |
+----------------------+                 +-----------------------+                 +---------------------------+
| PK customer_id (str) |                 | PK account_number(str)|                 | PK transaction_id (str)   |
|    name (str)        |                 | FK customer_id (str)  |                 | FK account_number (str)   |
| UQ email (str)       |                 |    account_type (str) |                 |    transaction_type (str) |
| UQ mobile (str)      |                 |    balance (int >= 0) |                 |    amount (int 1..100000) |
+----------------------+                 |    status (str)       |                 |    date (str)             |
                                         +-----------------------+                 |    balance_after_txn (int)|
                                                                                   +---------------------------+
```

### Cardinality & Lifecycle Rules
1. **Customer Lifecycle:** Created without an account (`BANK00001` onward). Name, email, and mobile may be updated, while `customer_id` is immutable. Customers are never deleted.
2. **Account Lifecycle:** Created only for an existing customer who has never had an account (`10000000001` onward), starting with `balance = 0` and `status = "ACTIVE"`. Once closed (only permitted when `balance == 0`), status becomes `"CLOSED"` permanently; no reopening or replacement account is allowed.
3. **Transaction Lifecycle:** Created only on `ACTIVE` accounts for valid whole-rupee deposits (`DEPOSIT`) or withdrawals (`WITHDRAWAL`) between ₹1 and ₹1,00,000 inclusive. Records are append-only (`TXN00001` onward) and remain readable after account closure.

---

## 3. Startup, Login & Menu Workflow

```text
Start (python main.py)
   │
   ▼
Check data/admin.json & data/banking_data.json
   ├── Neither exists ──► First-Launch Setup (create admin + empty store) ──┐
   ├── Exactly one exists ──► Stop safely with recovery error (no overwrite)│
   └── Both exist ──► Load & validate admin.json + banking_data.json        │
                          │ (if invalid/corrupt -> stop safely)             │
                          ▼                                                 │
                   Login Menu (1. Login, 2. Exit) ◄─────────────────────────┘
                          │
                     [1. Login] (max 3 consecutive failures -> terminate)
                          │
                          ▼
                   Admin Main Menu
                     ├── 1. Customer Management (Create, View, Search, Update)
                     ├── 2. Account Management (Create, View, Search, Close)
                     ├── 3. Transaction Management (Deposit, Withdraw, Balance, History)
                     ├── 4. Reports (5 reports x Individual/All + Optional JSON Export)
                     ├── 5. Logout (returns to Login Menu with fresh 3 attempts)
                     └── 6. Exit (terminates cleanly)
```

---

## 4. Deposit / Withdraw & Candidate-Save Workflow

```text
Deposit / Withdraw Request (account_number, raw_amount)
   │
   ▼
Validate account_number format & amount (int 1..100000) ──[Invalid]──► Raise ValidationError (no change)
   │
   ▼
Clone live state into candidate copy (copy.deepcopy)
   │
   ▼
Check account exists ──[Missing]──► Raise RecordNotFoundError (no change)
   │
   ▼
Check status == "ACTIVE" ──[CLOSED]──► Raise AccountClosedError (no change)
   │
   ▼
If WITHDRAWAL: check amount <= balance ──[Exceeds]──► Raise InsufficientFundsError (no change)
   │
   ▼
Compute new_balance = old_balance ± amount
Generate next TXN ID & local timestamp
Update candidate account["balance"] AND append candidate transaction together
   │
   ▼
StorageManager.commit_candidate(candidate):
   ├── Validate full candidate schema & ledger reconciliation
   ├── Write JSON to temporary file in data/, flush & fsync, close
   ├── Replace data/banking_data.json via os.replace()
   └── On write/replace error -> remove temp file, keep live state & original file unchanged
   │
   ▼
Adopt candidate as live in-memory state ──► Display TXN ID, amount & new balance
```

---

## 5. JSON Schemas & Example Fictional Records

### `data/banking_data.json`
```json
{
    "customers": [
        {
            "customer_id": "BANK00001",
            "name": "Sample Customer",
            "email": "sample@example.com",
            "mobile": "9876543210"
        }
    ],
    "accounts": [
        {
            "account_number": "10000000001",
            "customer_id": "BANK00001",
            "account_type": "Savings",
            "balance": 5000,
            "status": "ACTIVE"
        }
    ],
    "transactions": [
        {
            "transaction_id": "TXN00001",
            "account_number": "10000000001",
            "transaction_type": "DEPOSIT",
            "amount": 5000,
            "date": "2026-12-12 10:30:00",
            "balance_after_transaction": 5000
        }
    ]
}
```

### `data/admin.json`
Stores only `username`, random 16-byte `salt` (hex), `password_hash` (hex), `iterations` (`200000`), and `algorithm` (`"pbkdf2_hmac_sha256"`). Plaintext passwords are never stored or logged.

---

## 6. Why Centralized JSON & How Incorrect Balance Updates Are Prevented

1. **Why Centralized JSON:** Putting `customers`, `accounts`, and `transactions` in a single `banking_data.json` file allows both the updated account balance and the new transaction record to be saved in one `os.replace` operation. Separate files (e.g., `accounts.json` and `transactions.json`) could fall out of sync if one save succeeded and the second failed.
2. **Memory State vs. File State:** Live mutations never edit `self._data` in place. Mutations operate on a `copy.deepcopy` candidate. Only after validation and `os.replace` succeed does `self._data` point to the candidate.
3. **Preventing Incorrect Balance Updates:**
   - Inputs are checked before any state change (positive integer 1–1,00,000, active status, sufficient funds).
   - No `float` or `Decimal` rounding errors are possible because all monetary values are integers.
   - `StorageManager.validate_dataset()` replays every transaction in append order from `0` and verifies that every `balance_after_transaction` and every account's `balance` satisfies:
     $$\text{Balance} = \text{Total Successful Deposits} - \text{Total Successful Withdrawals}$$
   - If a file was externally corrupted or fails reconciliation, the application refuses to load it rather than operating on inconsistent balances.
