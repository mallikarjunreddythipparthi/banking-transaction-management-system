# Banking & Transaction Management System

A Python console application built for **Project 18** to simulate core banking operations for a single administrator using local JSON storage—no database or third-party packages required.

- **Student:** Thipparthi Mallikarjun Reddy (`CGH4538`, Batch `PFS-69`, Solo Project)
- **Trainer:** `[TBD — Confirm Trainer Name Before Submission]`
- **Repository:** https://github.com/mallikarjunreddythipparthi/banking-transaction-management-system
- **Tested On:** Python 3.11.3 (Windows)

> **Note:** This is an educational simulation. All records live in local JSON files (`data/banking_data.json` and `data/admin.json`) and no real money or payment network is involved.

---

## Features & Rules

- **Admin Login (`modules/auth.py`):** First-run setup creates one local administrator account stored as a salted PBKDF2-HMAC-SHA256 hash. Allows 3 consecutive failed login attempts per session before exiting, plus Logout and clean Exit.
- **Customers (`modules/customers.py`):** Create, list, search (by ID, name, email, or mobile), and update customers. Auto-generates immutable IDs (`BANK00001`–`BANK99999`) and enforces unique email and Indian 10-digit mobile numbers.
- **Accounts (`modules/accounts.py`):** Open one lifetime `Savings` or `Current` account per existing customer (`10000000001`–`99999999999`) starting at **₹0**. Accounts can only be closed when the balance is **₹0**, and closed records stay viewable.
- **Transactions (`modules/transactions.py`):** Deposit or withdraw whole-rupee amounts from **₹1 to ₹1,00,000** on active accounts (`TXN00001`–`TXN99999`). Overdrafts and closed-account transactions are rejected; balance checks and history remain read-only.
- **Reports (`modules/reports.py`):** Account Balance, Transaction History, Customer Accounts, Total Deposits, and Total Withdrawals—each supporting Individual Customer (by Customer ID or Account Number) or All Customers, with optional JSON export to `reports/`.

---

## Project Layout

```text
BANKING & TRANSACTION MANAGEMENT SYSTEM/
├── main.py               # Entry point, startup checks, login, and console menus
├── modules/
│   ├── auth.py           # Admin setup and password verification
│   ├── customers.py      # Customer CRUD and search
│   ├── accounts.py       # Account creation, lookup, and closure
│   ├── transactions.py   # Deposit, withdraw, balance, and history
│   ├── reports.py        # 5 reports and JSON export
│   ├── storage.py        # Centralized JSON load, ledger checks, and atomic saves
│   ├── validators.py     # Regex patterns, amount bounds, strict int checks
│   └── exceptions.py     # Custom domain and storage exceptions
├── tests/
│   └── test_banking.py   # Isolated unittest suite (21 tests)
├── docs/                 # Design doc, test matrix, slide outline, viva guide
├── data/                 # Created on first run (ignored by Git)
└── reports/              # Created on JSON export (ignored by Git)
```

Everything connects through `Customer (1) ── (0..1) Account ── (0..*) Transactions` inside `data/banking_data.json`. Every mutation clones the current state with `copy.deepcopy`, validates inputs and ledger totals (`Balance = Deposits - Withdrawals`), writes to a temporary file, and swaps `banking_data.json` via `os.replace()` so balances and transactions stay in sync.

---

## Getting Started

No installation or database setup is needed—everything uses the Python 3 standard library.

```powershell
cd "c:\Users\MALLIKARJUN REDDY\OneDrive\Desktop\BANKING & TRANSACTION MANAGEMENT SYSTEM"
python main.py
```

1. **First Launch:** When `data/admin.json` and `data/banking_data.json` do not exist yet, you'll be prompted to set a nonblank administrator username and password.
2. **Login:** Sign in from the Login menu to access Customer Management, Account Management, Transaction Management, and Reports.
3. **Recovery Safety:** If one data file is missing or corrupted on startup, the program stops safely without overwriting existing files.

---

## Testing & Sample Output

Run the automated test suite (uses temporary folders so your live `data/` and `reports/` are untouched):

```powershell
python -m unittest discover -s tests -v
```

- **Observed Result:** `Ran 21 tests in 5.386s — OK` on Python 3.11.3 (covers authentication, validation, duplicates, transaction boundaries, closed-account rules, simulated save failures, restart persistence, and the full end-to-end flow). Full matrix in [docs/test_cases.md](docs/test_cases.md).

**Sample Run Excerpt:**

```text
[Success] Customer created successfully:
Customer ID  Name                     Email                        Mobile      
------------------------------------------------------------------------------
BANK00001    Sample Customer          sample@example.com           9876543210  

[Success] Account created with opening balance ₹0:
Account No     Customer ID   Type              Balance Status  
----------------------------------------------------------------
10000000001    BANK00001     Savings                ₹0 ACTIVE  

[Success] DEPOSIT completed | Transaction ID: TXN00001 | Amount: ₹5,000 | Updated Balance: ₹5,000
[Error] Insufficient balance. Available balance is 3800, requested withdrawal is 4000.
```

---

## Notes & Limitations

- **Standard Library Extras:** Alongside core Python concepts (OOP, regex `re.fullmatch`, `json`, `datetime`, custom exceptions), this project uses `hashlib`, `secrets`, `getpass`, `os`, `tempfile`, and `copy` specifically for password hashing, hidden input, and safe file replacement.
- **Scope Limits:** Built for a single local operator running one instance at a time; no multi-user locking, real payments, transfers, interest, or database engine.
- **Contribution & Docs:** Built by Thipparthi Mallikarjun Reddy (`CGH4538`) with AI-assisted coding and review guidance (Antigravity). Detailed architecture, slide outline, and viva prep are in [docs/project_design.md](docs/project_design.md), [docs/presentation_outline.md](docs/presentation_outline.md), and [docs/video_and_viva_guide.md](docs/video_and_viva_guide.md).
