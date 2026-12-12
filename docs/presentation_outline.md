# Presentation Outline (12 Slides)

> **Note:** This file is a slide-ready content outline for the student's presentation deck. A `.pptx` PowerPoint file has not been generated yet and should be assembled by the student in PowerPoint / Google Slides using real terminal screenshots after final review.

---

### Slide 1: Title
- **Title:** Banking & Transaction Management System (Project 18)
- **Student:** Thipparthi Mallikarjun Reddy
- **Registration ID:** CGH4538
- **Batch:** PFS-69 (Python Full Stack)
- **Submission Type:** Individual Project (Team Size: 1)
- **Trainer:** `[TBD — Confirm Trainer Name]`

### Slide 2: Problem Statement
- Manual or poorly validated banking records risk duplicate customer data, negative balances, transactions on closed accounts, and mismatched transaction ledgers.
- Without safe file writes, a failed save between updating an account balance and recording a transaction causes permanent inconsistency.
- Goal: Build a clean, reliable, educational console banking simulation using Python and centralized JSON storage.

### Slide 3: Objectives
- Implement end-to-end Customer, Account, Transaction, and Reporting workflows for a single local administrator.
- Enforce strict business invariants (₹0 opening balance, ₹1–₹1,00,000 whole-rupee transactions, one lifetime account per customer, zero-balance closure).
- Guarantee balance consistency (`Balance = Deposits - Withdrawals`) across restarts using single-file atomic JSON replacement.

### Slide 4: Key Features
- **Authentication:** First-run setup, salted PBKDF2-HMAC-SHA256 hash, 3-attempt lockout per session, Logout/Exit.
- **Customers:** Auto-ID (`BANK00001`), Create, View All, Search (ID/Name/Email/Mobile), Update.
- **Accounts:** Auto-ID (`10000000001`), Savings/Current, ₹0 start, Search, Zero-balance Closure.
- **Transactions:** Deposit, Withdraw, Check Balance, Transaction History (`TXN00001`).
- **Reports:** 5 required reports × 2 scopes (Individual / All) + optional JSON export.

### Slide 5: Technologies & Python Concepts
- **Runtime:** Python 3.11.3 (zero external dependencies; no database).
- **Core Concepts:** Data structures (`dict`, `list`, `tuple`, `set`), integers, loops, functions, modular OOP classes, custom exceptions, `re.fullmatch`, `json`, `datetime`.
- **Supplemental Standard-Library Helpers:** `hashlib` + `secrets` (password hashing), `getpass` (hidden prompt), `os` + `tempfile` + `copy.deepcopy` (atomic file replacement).

### Slide 6: Project Structure & OOP Design
- Modular layout: `main.py` (CLI boundary) + `modules/` (`validators.py`, `exceptions.py`, `storage.py`, `auth.py`, `customers.py`, `accounts.py`, `transactions.py`, `reports.py`).
- Separation of concerns: business classes call `StorageManager`, making every core method testable without `input()`.
- Entity relationship: `Customer (1) — (0..1) Account — (0..*) Transactions`.

### Slide 7: Application Workflow
- Startup checks `data/admin.json` and `data/banking_data.json` (fresh setup vs load vs incomplete-install protection).
- Login Menu (`1. Login`, `2. Exit`) guards Admin Main Menu.
- Loop-driven menus for Customer, Account, Transaction, and Reports with safe invalid-choice handling and Logout/Exit.

### Slide 8: Important Banking Logic
- Shared `_execute_transaction()` helper handles both deposits and withdrawals uniformly.
- Enforces `ACTIVE` account status, `1 <= amount <= 100000`, and `amount <= current_balance`.
- `AccountManager.close_account()` enforces `balance == 0` and preserves closed account + history permanently.

### Slide 9: Validation & Exception Handling
- Regex (`re.fullmatch`) validates IDs (`BANK[0-9]{5}`, `[0-9]{11}`, `TXN[0-9]{5}`), names, emails, Indian 10-digit mobiles (`[6-9][0-9]{9}`), and ASCII digit amounts.
- Strict integer checks reject `float` and `bool` values.
- Custom exception hierarchy (`ValidationError`, `InsufficientFundsError`, `AccountClosedError`, `DataIntegrityError`, etc.) ensures clean user messages without crash tracebacks.

### Slide 10: JSON File Handling & Persistence
- Single centralized `data/banking_data.json` keeps customers, accounts, and transactions synchronized.
- Candidate-save pattern: `deepcopy` → mutate candidate → `validate_dataset()` (including full ledger reconciliation) → write temp file → `os.replace()` → adopt in memory.
- Protects against malformed JSON, missing files, and failed writes without overwriting good data.

### Slide 11: Testing & Sample Output
- Isolated `unittest` suite (`tests/test_banking.py`): **21 tests passed in 5.203s** on Python 3.11.3.
- Covers authentication, validation, duplicates, boundaries (`₹1`, `₹1,00,000`, `₹1,00,001`), closed-account rejections, simulated save failures, restart persistence, and the full end-to-end demo flow.
- Show real terminal output screenshot (to be inserted by student).

### Slide 12: Conclusion, Learnings & Contribution
- **Learnings:** Modular Python design, regex validation, safe JSON persistence, ledger reconciliation, and automated testing.
- **Limitations:** Single trusted local admin, no multi-process concurrency, educational simulation only.
- **Contribution:** Individual project by Thipparthi Mallikarjun Reddy (`CGH4538`), built and reviewed with AI-assisted development guidance, verified via local automated tests.
