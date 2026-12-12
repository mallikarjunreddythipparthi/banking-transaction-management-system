# Banking & Transaction Management System (Project 18)

## 1. Project Details

| Field | Details |
|---|---|
| **Project ID & Title** | Project 18 — Banking & Transaction Management System |
| **Student Name** | Thipparthi Mallikarjun Reddy |
| **Registration ID** | CGH4538 |
| **Batch** | PFS-69 (Python Full Stack) |
| **Team Size** | 1 (Individual Project) |
| **Trainer Name** | `[TBD — Confirm Trainer Name Before Submission]` |
| **GitHub Repository URL** | https://github.com/mallikarjunreddythipparthi/banking-transaction-management-system |
| **Application Type** | Python Console-Based Application |
| **Storage** | Local JSON Files Only (No Database) |
| **Tested Python Version** | Python 3.11.3 (Windows) |

### Objective & Problem Statement

This project is a local, educational **Banking & Transaction Management System** built in Python for a single administrator to manage customers, bank accounts, deposits, withdrawals, and reports using centralized JSON persistence.

In simulated banking applications, invalid inputs, duplicate customer records, negative balances, transactions on closed accounts, or partial file writes can corrupt account balances and transaction ledgers. This system prevents those defects by validating all inputs with regular expressions and strict integer rules, enforcing business invariants before any mutation, and committing account balance updates together with their matching transaction record in a single safe file replacement.

> **Educational Scope Notice:** This application is a local educational simulation. All transactions update simulated JSON records only—no real money, real banking network, or payment gateway is involved.

---

## 2. Functional Features & Approved Business Rules

### Implemented Features
1. **Administrator Authentication (`modules/auth.py`):**
   - Interactive first-launch setup for a single local administrator (username, password, confirmation).
   - No hardcoded default credentials.
   - Salted PBKDF2-HMAC-SHA256 password hashing stored in `data/admin.json`.
   - Login, Logout, Exit, and termination after **3 consecutive failed login attempts**.
2. **Customer Management (`modules/customers.py`):**
   - Create Customer (auto-generated ID `BANK00001`..`BANK99999`).
   - View All Customers.
   - Search Customer by Customer ID, Name (case-insensitive substring), Email (case-insensitive exact), or Mobile.
   - Update Customer Name, Email, or Mobile (Customer ID is immutable).
3. **Account Management (`modules/accounts.py`):**
   - Create Account (`Savings` or `Current`) for an existing customer, starting at **₹0** opening balance (`ACTIVE` status).
   - One account per customer in their lifetime (including `CLOSED` accounts).
   - View All Accounts (both `ACTIVE` and `CLOSED`).
   - Search Account by 11-digit Account Number (`10000000001`..`99999999999`) or Customer ID.
   - Close Account only when balance is exactly **₹0**; records and history are preserved permanently.
4. **Transaction Management (`modules/transactions.py`):**
   - Deposit and Withdraw whole-rupee amounts from **₹1 to ₹1,00,000 inclusive** (`MAX_TRANSACTION_AMOUNT = 100000`).
   - Withdrawals cannot exceed current balance (no overdrafts, no negative balances).
   - Closed accounts reject deposits and withdrawals.
   - Read-only Check Balance and Transaction History (available for both `ACTIVE` and `CLOSED` accounts).
5. **Reports & Export (`modules/reports.py`):**
   - Five reports: **Account Balance Report**, **Transaction History Report**, **Customer Accounts Report**, **Total Deposits Report**, and **Total Withdrawals Report**.
   - Each supports **Individual Customer** (lookup by Customer ID or Account Number) and **All Customers** (consolidated).
   - Optional JSON export saved to `reports/` with unique descriptive filenames.

### Approved Business Rules Summary
- **Single Admin Only:** No customer registration portal or customer login.
- **Opening Balance:** ₹0 (no mandatory opening deposit, no minimum maintained balance, no special minimum withdrawal amount).
- **Whole Rupees Only:** All monetary amounts and balances are strict Python/JSON integers (`int`, never `float`, `Decimal`, or `bool`).
- **No Deletions or Reopening:** Customers, accounts, and transactions are never deleted; closed accounts cannot be reopened or replaced.

---

## 3. Technologies & Python Concepts Used

- **Language:** Python 3 (tested on **Python 3.11.3**).
- **External Dependencies:** **None** (100% Python standard library; no third-party packages or `requirements.txt` needed).

### Core Course Concepts Used
- Variables, identifiers, strings, integers, booleans, lists, tuples, sets, and dictionaries.
- Type conversion, arithmetic/comparison operators, f-strings, and tabular console formatting.
- Conditionals (`if`/`elif`/`else`), `while` and `for` loops, `break`, `continue`, and modular functions.
- Object-oriented programming with simple service/manager classes (`StorageManager`, `AuthManager`, `CustomerManager`, `AccountManager`, `TransactionManager`, `ReportManager`), constructors, and encapsulation.
- Custom exception hierarchy (`modules/exceptions.py`) with `try`/`except`/`finally`.
- Regular expressions (`re.fullmatch`) for strict format validation.
- File handling (`open` with UTF-8), `json` (`json.load`/`json.dump`), and `datetime` for timestamps.
- Comprehensions, `sum()`, `max()`, and `any()`.

### Approved Supplemental Standard-Library Helpers
The following standard-library modules are used specifically to satisfy the approved JSON storage, password hashing, and safe-write requirements (not presented as part of the basic Python syllabus):
- `hashlib` (`pbkdf2_hmac`) and `secrets` (`token_bytes`, `compare_digest`) for salted password hashing and constant-time comparison.
- `getpass` for non-echoed password prompts in interactive terminals.
- `os`, `tempfile`, and `copy.deepcopy` for project-relative paths, candidate dataset cloning, and temporary-file atomic replacement (`os.replace`).

---

## 4. Project Structure, Classes & Data Relationships

```text
BANKING & TRANSACTION MANAGEMENT SYSTEM/
├── main.py                       # CLI entry point, startup/login flow, and menus
├── modules/
│   ├── __init__.py
│   ├── exceptions.py             # Custom banking and storage exceptions
│   ├── validators.py             # Regex patterns, amount bounds, strict integer checks
│   ├── storage.py                # Centralized JSON load, schema/ledger validation, atomic save
│   ├── auth.py                   # First-launch setup & PBKDF2-HMAC-SHA256 login verification
│   ├── customers.py              # CustomerManager (CRUD & search)
│   ├── accounts.py               # AccountManager (create, list, search, zero-balance close)
│   ├── transactions.py           # TransactionManager (deposit, withdraw, balance, history)
│   └── reports.py                # ReportManager (5 reports, 2 scopes, JSON export)
├── tests/
│   └── test_banking.py           # Isolated unittest suite (21 tests covering A/C/B/M/I/T/R/P)
├── docs/
│   ├── project_design.md         # Architecture, ER diagram, flowcharts, and schemas
│   ├── test_cases.md             # Test matrix, execution results, and captured sample output
│   ├── presentation_outline.md   # 12-slide presentation outline
│   └── video_and_viva_guide.md   # Demo checklist, viva Q&A, and live modification exercise
├── data/                         # Created on first run (ignored in Git)
│   ├── banking_data.json
│   └── admin.json
├── reports/                      # Created on JSON report export (ignored in Git)
├── .gitignore
└── README.md
```

### Data Relationships
```text
Customer (1) ──── (0 or 1) Account ──── (0 or many) Transactions
```
All banking entities live inside `data/banking_data.json` under `"customers"`, `"accounts"`, and `"transactions"`.

---

## 5. Key Technical Safeguards

- **Regex & Input Validation (`modules/validators.py`):** Uses `re.fullmatch` for `BANK[0-9]{5}`, `[0-9]{11}`, `TXN[0-9]{5}`, `[A-Za-z ]+` (after trimming), email format, `[6-9][0-9]{9}` mobile, and `[0-9]+` whole-rupee amounts (`1 <= amount <= 100000`).
- **Uniqueness Constraints:** Email (case-insensitive) and mobile must be unique across all customers (updates exclude the record being edited). Each customer can have at most one account across their lifetime.
- **Sequential ID Generation:** Computed from the maximum existing numeric ID in each collection + 1 (not by list length), formatted with zero-padding, and rejected cleanly if the 5-digit or 11-digit ceiling is reached.
- **Integer Arithmetic & Balance Integrity:** Rejects `float`, `Decimal`, and `bool` values. On every deposit or withdrawal, `StorageManager.get_candidate_copy()` creates a `copy.deepcopy` candidate, updates both `account["balance"]` and `transactions.append(...)` in the candidate, validates the entire dataset and ledger reconciliation (`Balance = Total Deposits - Total Withdrawals`), writes to a temporary file in `data/`, flushes/closes it, and replaces `banking_data.json` via `os.replace`. Only after disk commit succeeds is the candidate adopted in memory.
- **Corruption & Incomplete Install Protection:** At startup, if only one of `admin.json` or `banking_data.json` exists, or if either file is malformed or fails ledger reconciliation, the app stops safely with recovery instructions without overwriting existing files.

---

## 6. Setup & Run Instructions

No external packages or database setup are required.

1. Open a terminal in the project directory:
   ```powershell
   cd "c:\Users\MALLIKARJUN REDDY\OneDrive\Desktop\BANKING & TRANSACTION MANAGEMENT SYSTEM"
   ```
2. Run the application:
   ```powershell
   python main.py
   ```
3. **First-Run Setup:** On a clean installation (when neither `data/admin.json` nor `data/banking_data.json` exists), you will be prompted to set a nonblank administrator username and password (with confirmation). Both files are created inside `data/`, and you are then directed to the login screen.
4. **Subsequent Runs:** Choose `1. Login` and enter your configured administrator credentials to access the Main Menu (`Customer Management`, `Account Management`, `Transaction Management`, `Reports`, `Logout`, `Exit`).

> **Terminal Note:** Password input is hidden via `getpass.getpass()` in interactive terminals. If stdin is non-interactive (piped), input falls back to standard line reading. Rupee display uses `₹` when supported by stdout encoding and falls back to `INR ` otherwise.

---

## 7. Testing Instructions & Results

Run the isolated automated test suite (uses temporary directories so live `data/` and `reports/` are untouched):

```powershell
python -m unittest discover -s tests -v
```

- **Tested Environment:** Python 3.11.3 on Windows.
- **Observed Result:** `Ran 21 tests in 5.203s — OK` (all 21 test methods passed, covering `A01–A06`, `C01–C10`, `B01–B09`, `M01–M02`, `I01–I02`, `T01–T20`, `R01–R06`, `P01–P09`, subprocess piped stdin/EOF, and the full Section 11.4 demonstration scenario).
- See [docs/test_cases.md](docs/test_cases.md) for the detailed test matrix and captured sample output.

---

## 8. Sample Terminal Output (Captured)

Excerpt captured from executing the end-to-end demonstration flow in `tests/test_banking.py`:

```text
================================================================
CREATE CUSTOMER
================================================================

[Success] Customer created successfully:
Customer ID  Name                     Email                        Mobile      
------------------------------------------------------------------------------
BANK00001    Sample Customer          sample@example.com           9876543210  

================================================================
CREATE ACCOUNT
================================================================
Select Account Type:
1. Savings
2. Current
3. Back

[Success] Account created with opening balance ₹0:
Account No     Customer ID   Type              Balance Status  
----------------------------------------------------------------
10000000001    BANK00001     Savings                ₹0 ACTIVE  

================================================================
DEPOSIT
================================================================

[Success] DEPOSIT completed | Transaction ID: TXN00001 | Amount: ₹5,000 | Updated Balance: ₹5,000

================================================================
WITHDRAW
================================================================
[Error] Insufficient balance. Available balance is 3800, requested withdrawal is 4000.

================================================================
TOTAL DEPOSITS REPORT (Individual Customer)
================================================================
Generated At: 2026-12-12 15:47:23
Lookup (customer_id): BANK00001

Customer: BANK00001 - Sample Customer
Account: 10000000001 (CLOSED)
Successful Deposits Count: 1
Total Deposits: ₹5,000
```

> Image screenshots for `screenshots/` are not yet captured; see [docs/test_cases.md](docs/test_cases.md) for details.

---

## 9. Individual Contribution & Disclosure

- **Author:** Thipparthi Mallikarjun Reddy (`CGH4538`, Batch `PFS-69`), sole student responsible for this individual project.
- **Development Disclosure:** Requirements analysis, modular Python implementation, automated tests, and documentation were developed with AI-assisted coding and review guidance (Antigravity). The student is responsible for reviewing, running, understanding, and explaining all modules and preparing the final manual deliverables (screenshots, presentation deck, and explanation video).

---

## 10. Limitations

- **Single Trusted Operator:** Designed for one local administrator running one console instance at a time; no multi-user concurrency control or file locking.
- **Educational Local Authentication:** `data/admin.json` stores salted PBKDF2 hashes, and the 3-attempt limit applies per login session only; anyone with local filesystem access can inspect or delete local JSON files.
- **No Production Banking Features:** No real money movement, transfers, interest, loans, fees, overdrafts, KYC, or database engine.
- **Atomic File Replacement Scope:** Replacing `banking_data.json` via a temporary file reduces partial-write and balance/history mismatch risks, but does not provide full ACID database guarantees against OS/power failures or manual external file tampering.
