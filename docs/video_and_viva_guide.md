# Explanation Video & Viva Preparation Guide

## 1. Explanation Video Checklist (Solo Submission)

Record a real screen-and-voice walkthrough demonstrating every module and proving persistence. Use fictional customer data only, and **never expose real passwords or copy `data/admin.json` hashes on screen if avoidable**.

### Recommended Recording Flow
1. **Introduction (30–45s):**
   - State your name (Thipparthi Mallikarjun Reddy), Registration ID (`CGH4538`), Batch (`PFS-69`), and Project 18 (Banking & Transaction Management System).
   - Explain that it is a solo Python console project using centralized JSON storage (no database, no third-party libraries).
2. **Project Structure & Code Overview (2–3 min):**
   - Show the folder tree: `main.py`, `modules/`, `tests/`, `docs/`, `.gitignore`.
   - Briefly walk through each module:
     - `validators.py` (regex patterns, `MAX_TRANSACTION_AMOUNT = 100000`, `is_strict_int`).
     - `exceptions.py` (custom `BankingError` subclasses).
     - `storage.py` (`StorageManager`, `validate_dataset`, `commit_candidate`, `atomic_write_json`).
     - `auth.py` (`AuthManager`, salted PBKDF2-HMAC-SHA256).
     - `customers.py`, `accounts.py`, `transactions.py`, `reports.py`.
3. **Live Application Demonstration (4–5 min):**
   - Launch `python main.py` in a clean directory to show first-run administrator setup, then log in (also briefly show an invalid login attempt decrementing attempts).
   - **Customers:** Create `Sample Customer` (`BANK00001`), attempt an invalid email/duplicate mobile (rejected), search customer, update a field.
   - **Accounts:** Create `Savings` account (`10000000001`, opening balance ₹0), show one-account-per-customer rejection if attempted again.
   - **Transactions:**
     - Deposit ₹5,000 → balance ₹5,000 (`TXN00001`).
     - Withdraw ₹1,200 → balance ₹3,800 (`TXN00002`).
     - Attempt withdrawal ₹4,000 → rejected (insufficient balance, stays ₹3,800).
     - Attempt decimal deposit `100.50` → rejected.
   - **Closure & Closed-Account Behavior:**
     - Attempt close at ₹3,800 → rejected.
     - Withdraw remaining ₹3,800 → balance ₹0 (`TXN00003`).
     - Close account → status `CLOSED`.
     - Attempt deposit on `CLOSED` account → rejected; view Transaction History → still accessible!
   - **Reports & Export:** Run an individual report and a consolidated report, export to JSON in `reports/`.
   - **Persistence Proof:** Exit `main.py`, restart `python main.py`, log in again, and show the customer, closed account, history, and exported report file are intact.
4. **Automated Tests Proof (1 min):**
   - Run `python -m unittest discover -s tests -v` and show all 21 tests passing.

---

## 2. Viva Questions & Model Answers

**Q1. Why are Customers and Accounts stored as separate collections instead of one combined record?**  
**A:** Separating them models the real domain relationship cleanly: a customer can exist before opening an account (`Customer (1) — (0..1) Account`), and customer contact details (`name`, `email`, `mobile`) can be updated without touching account numbers, balances, or transaction history.

**Q2. Why did you use centralized JSON (`banking_data.json`) instead of SQL or multiple JSON files?**  
**A:** JSON was chosen instead of MySQL/SQLite for local file-based storage. Keeping `customers`, `accounts`, and `transactions` in one JSON file lets us update an account balance and append its transaction record together in a single `os.replace()` call, preventing cross-file mismatches.

**Q3. How are Customer IDs, Account Numbers, and Transaction IDs guaranteed to be unique?**  
**A:** Each manager finds the maximum existing numeric identifier in its collection and adds 1 (rather than using list length, which could collide if records were ever missing), checks against the upper limit (`BANK99999`, `99999999999`, `TXN99999`), and verifies uniqueness in a set before saving.

**Q4. Why do you represent money as integers (`int`) instead of `float`?**  
**A:** Binary floating-point numbers (`float`) can introduce precision rounding errors (e.g., `0.1 + 0.2 != 0.3`). The approved rules specify whole rupees only, so `validators.py` uses `is_strict_int` (rejecting both `float` and `bool`) and ASCII-digit regex `[0-9]+`.

**Q5. How do you enforce transaction amounts and account status rules?**  
**A:** `TransactionManager._execute_transaction()` first runs `validate_account_number()` and `validate_transaction_amount()` (`1 <= amount <= 100000`). It then verifies the account exists, checks `account["status"] == "ACTIVE"` (raising `AccountClosedError` if `CLOSED`), and for withdrawals verifies `amount <= current_balance` (raising `InsufficientFundsError` otherwise).

**Q6. How does the application prevent incorrect balance updates if a save fails?**  
**A:** Mutations never modify live memory directly. `StorageManager.get_candidate_copy()` creates a `copy.deepcopy`, applies both the new balance and the new transaction to the candidate, runs `validate_dataset()` (which replays every transaction from `0` to verify `Balance = Deposits - Withdrawals`), writes to a temporary file in `data/`, flushes/closes, and calls `os.replace()`. If anything fails before `os.replace()` completes, the original file and in-memory state remain completely untouched.

**Q7. What happens if `banking_data.json` or `admin.json` is corrupted or one file is missing?**  
**A:** At startup, `BankingCLI.initialize_or_load()` checks both files. If only one exists, or if JSON parsing or ledger reconciliation fails, it raises `DataIntegrityError`, prints recovery instructions, and stops safely without overwriting or resetting existing data.

**Q8. How do reports calculate Total Deposits and Total Withdrawals?**  
**A:** `ReportManager` filters recorded transactions by `transaction_type == "DEPOSIT"` or `"WITHDRAWAL"` (and by `account_number` for individual scope) and uses `sum(t["amount"] for t in ...)`. It never treats current balance as total deposits and includes historical transactions of closed accounts.

**Q9. Why did you use OOP classes, regex, custom exceptions, and password hashing?**  
**A:** OOP manager classes (`StorageManager`, `AuthManager`, `CustomerManager`, `AccountManager`, `TransactionManager`, `ReportManager`) keep business logic separate from CLI `input()`/`print()` so methods are modular and unit-testable. Regex (`re.fullmatch`) enforces exact format rules. Custom exceptions distinguish validation errors from business-rule failures cleanly. Salted `pbkdf2_hmac` with `secrets.compare_digest` ensures administrator passwords are never stored in plaintext.

**Q10. What are the main limitations of this system?**  
**A:** It is an educational single-administrator local simulation: there is no database engine, no multi-user concurrency/file locking, no network/payment integration, and local JSON files can still be inspected or deleted by anyone with OS access to the machine.

---

## 3. Live-Code Modification Practice (For Viva)

Trainers often ask you to make a small change live and prove it works. Practice this exercise:

1. Open [modules/validators.py](../modules/validators.py) and inspect line 7:
   ```python
   MAX_TRANSACTION_AMOUNT = 100000
   ```
2. Temporarily change `100000` to `50000` and notice how `validate_transaction_amount()` and `close_account()` error messages automatically pick up the new limit because the constant is centralized.
3. Run the transaction tests:
   ```powershell
   python -m unittest tests.test_banking.TestTransactions -v
   ```
   Observe that `T02` (`100000` deposit) and `T12` (`100000` withdrawal) now fail as expected because the limit was lowered to `50000`.
4. Restore `MAX_TRANSACTION_AMOUNT = 100000` and rerun the full suite (`python -m unittest discover -s tests -v`) to confirm all 21 tests pass again!
