# Test Documentation & Execution Results

## 1. Test Environment & Summary

- **Python Version Tested:** Python 3.11.3 (Windows)
- **Test File:** [tests/test_banking.py](../tests/test_banking.py)
- **Isolation:** Every test uses a `tempfile.TemporaryDirectory()` so live `data/` and `reports/` files are never touched. All test records are fictional.
- **Command Run:**
  ```powershell
  python -m unittest discover -s tests -v
  ```
- **Observed Result:** `Ran 21 tests in 5.203s — OK` (21/21 automated test methods passed, 0 failures, 0 skipped).
- **Visual Screenshots Status:** Terminal screenshot images in `screenshots/` are **Not Yet Captured** (to be captured manually by the student during final interactive walkthrough). Verbatim captured console output is included in Section 5 below.

---

## 2. Functional, Validation & Menu Test Cases

| ID | Scenario / Inputs | Expected Result | Actual Observed Result | Status |
|---|---|---|---|---|
| A01 | Fresh launch; create matching nonblank credentials (`bankadmin` / `Pass@123`) | Empty store & hashed `admin.json` created; no plaintext password | Verified in `test_a01_a06_setup_hash_and_restart_login`; raw JSON has no plaintext | Pass |
| A02 | First-run blank username, blank password, or mismatched confirm | Reject safely; no `admin.json` written | Verified in `test_a02_blank_or_mismatched_credentials_rejected` | Pass |
| A03 | Correct administrator credentials | Login succeeds; Admin Main Menu displayed | Verified in `test_a03_a04_a05_cli_login_failures_logout_and_relogin` | Pass |
| A04 | Wrong credentials 3 consecutive times | Neutral failure + remaining count; exits after 3rd | Verified; returns exit code `1` after 3rd failure | Pass |
| A05 | Logout, then log in again | Returns to login; fresh 3-attempt allowance | Verified; succeeded on 3rd attempt after relogin | Pass |
| A06 | Restart with existing `admin.json` | Verifies against saved hash; rejects re-creation | Verified with fresh `AuthManager` instance | Pass |
| C01 | Create valid customer (`Sample Customer`, `sample@example.com`, `9876543210`) | Assigned `BANK00001`, persisted | Verified in `test_c01_create_valid_customer` | Pass |
| C02 | Blank/numeric name, bad email, invalid 9/11-digit or starting-with-5 mobile | Reject with `ValidationError`; 0 records added | Verified in `test_c02_invalid_customer_inputs_rejected` | Pass |
| C03 | Duplicate email (lowercase vs mixed case) | Reject with `DuplicateRecordError`; no record | Verified in `test_c03_c04_duplicate_email_case_variant_and_mobile` | Pass |
| C04 | Duplicate mobile number | Reject with `DuplicateRecordError`; no record | Verified in `test_c03_c04_duplicate_email_case_variant_and_mobile` | Pass |
| C05 | List all customers and search by ID, name, email, mobile | Matching results returned, no mutation | Verified in `test_c05_c06_c07_list_and_search_customers` | Pass |
| C06 | Search name matching multiple customers (`aarav`) | Returns all matching customer records | Verified; returned 2 matching records | Pass |
| C07 | Search invalid ID (`BAD123`) vs valid unknown ID (`BANK99999`) | Validation error vs empty result | Verified in `test_c05_c06_c07_list_and_search_customers` | Pass |
| C08 | Update customer name/email/mobile to valid new values | Only edited field changes; ID preserved | Verified in `test_c08_c09_c10_update_customer` | Pass |
| C09 | Update customer to own existing email (case variant) or mobile | Succeeds without false duplicate error | Verified in `test_c08_c09_c10_update_customer` | Pass |
| C10 | Update email/mobile to another customer's value | Reject with `DuplicateRecordError`; old value kept | Verified in `test_c08_c09_c10_update_customer` | Pass |
| B01 | Create `Savings` account for `BANK00001` | `10000000001`, balance `0`, `ACTIVE` | Verified in `test_b01_b02_b03_b04_create_account_and_rules` | Pass |
| B02 | Create account for invalid or nonexistent customer | Reject; no account created | Verified (`ValidationError` / `RecordNotFoundError`) | Pass |
| B03 | Create second account for same customer (active or after closure) | Reject with `DuplicateRecordError` | Verified in `test_b01_b02_b03_b04_create_account_and_rules` | Pass |
| B04 | Invalid account type (`FixedDeposit`) | Reject with `ValidationError` | Verified | Pass |
| B05 | View and search by account number / customer ID | Returns ACTIVE/CLOSED details; invalid vs missing distinguished | Verified in `test_b05_b06_b07_b08_b09_search_close_and_closed_reads` | Pass |
| B06 | Close zero-balance `ACTIVE` account | Status becomes `CLOSED`; history retained | Verified | Pass |
| B07 | Close account with positive balance (`500`) | Reject with `AccountClosureError`; remains `ACTIVE` | Verified | Pass |
| B08 | Close already `CLOSED` account | Reject with `AccountClosedError` | Verified | Pass |
| B09 | Check balance and transaction history on `CLOSED` account | Succeeds read-only; shows `0` and 2 txns | Verified | Pass |
| M01 | Invalid menu input (`badchoice`) | Safe error and retry on current menu | Verified in `test_section_11_4_full_cli_demonstration_and_m01_m02` | Pass |
| M02 | Back, Logout, Exit, and EOF (`""`) | Clean navigation and exit without crash | Verified in `test_section_11_4...` and `test_subprocess_piped_stdin_and_eof_exit` | Pass |
| I01 | Create entities after restart | Continues with `BANK00002`, `10000000002` | Verified in `test_p01_p02_i01_p07_p09_restart_persistence` | Pass |
| I02 | Exhausted 5-digit / 11-digit sequence (`BANK99999`, `TXN99999`, `99999999999`) | Rejects cleanly with `IdentifierExhaustedError` | Verified in `test_i02_exhausted_id_sequence_rejected` | Pass |

---

## 3. Transaction-Specific Test Cases (T01–T20)

| ID | Starting Balance | Operation | Expected Result | Actual Result | Status |
|---|---:|---|---|---|---|
| T01 | 0 | Deposit `1` | Accept / `1` | Accepted, `balance_after_transaction == 1` | Pass |
| T02 | 0 | Deposit `100000` | Accept / `100000` | Accepted, `balance_after_transaction == 100000` | Pass |
| T03 | 500 | Deposit `100001` | Reject / `500` | `ValidationError`, balance `500` | Pass |
| T04 | 500 | Deposit `0` or `-100` | Reject / `500` | `ValidationError`, balance `500` | Pass |
| T05 | 500 | Deposit `500.50`, `500.0`, `1e3`, `abc`, `₹500`, `1,000`, `""` | Reject / `500` | All rejected with `ValidationError`, balance `500` | Pass |
| T06 | 500 | Withdraw `1` | Accept / `499` | Accepted, balance `499` | Pass |
| T07 | 500 | Withdraw `50` | Accept / `450` | Accepted, balance `450` | Pass |
| T08 | 500 | Withdraw `500` | Accept / `0` | Accepted, balance `0` | Pass |
| T09 | 75 | Withdraw `75` | Accept / `0` | Accepted, balance `0` | Pass |
| T10 | 500 | Withdraw `501` | Reject / `500` | `InsufficientFundsError`, balance `500` | Pass |
| T11 | 0 | Withdraw `1` | Reject / `0` | `InsufficientFundsError`, balance `0` | Pass |
| T12 | 100000 | Withdraw `100000` | Accept / `0` | Accepted, balance `0` | Pass |
| T13 | 200000 | Withdraw `100001` | Reject / `200000` | `ValidationError`, balance `200000` | Pass |
| T14 | 500 | Withdraw `0` or `-100` | Reject / `500` | `ValidationError`, balance `500` | Pass |
| T15 | 500 | Withdraw `100.50`, `100.0`, `1e3`, `text` | Reject / `500` | All rejected with `ValidationError`, balance `500` | Pass |
| T16 | 0, CLOSED | Deposit or withdraw `1` | Reject, no transaction | `AccountClosedError`, no transaction added | Pass |
| T17 | N/A | Nonexistent/invalid account | Reject, no changes | `ValidationError` / `RecordNotFoundError` | Pass |
| T18 | 0 | +1000, -400, +200, -800 | Balances 1000, 600, 800, 0; 4 txns | Exact match across all 4 txns | Pass |
| T19 | Any | Check balance & history | Accurate read-only output | Verified; no mutation | Pass |
| T20 | 500 | Simulated save failure during deposit/withdraw | Disk & memory unchanged at `500` | `StorageError` raised; disk & memory unchanged | Pass |

---

## 4. Reports & Persistence Test Cases (R01–R06, P01–P09)

| ID | Scenario | Expected Result | Actual Result | Status |
|---|---|---|---|---|
| R01 | Individual report by Customer ID & Account Number | Resolves same customer & account | Both return `total_deposits == 5000` | Pass |
| R02 | All 5 consolidated reports | Accurate records and totals | Verified in `test_r01_to_r06_reports_and_export` | Pass |
| R03 | Empty dataset & customer without account | Clear zero/no-account output | `total_customers == 0`; `has_account == False` | Pass |
| R04 | Closed account in reports | History & totals retained; balance 0 | Verified; deposits/withdrawals `5000`, balance `0` | Pass |
| R05 | Export all 5 reports to JSON | Valid indented JSON, no secrets | Verified all 5 files written, no `password_hash` | Pass |
| R06 | Simulate export failure | Bank data unaffected | Verified `banking_data.json` byte-for-byte identical | Pass |
| P01 | Create, deposit, withdraw, restart | All records & balances persist | Verified across `StorageManager` restarts | Pass |
| P02 | Update customer, close account, restart | Edits & `CLOSED` status persist | Verified across restarts | Pass |
| P03 | Malformed JSON (`{broken json`) | `DataIntegrityError`; original untouched | Verified file content preserved | Pass |
| P04 | Missing `admin.json` while `banking_data.json` exists | Refuses to overwrite; safe stop | Verified `initialize_or_load()` returns `False` | Pass |
| P05 | Missing key, orphan account, mismatched balance | `DataIntegrityError` raised | All 3 corruptions detected and rejected | Pass |
| P06 | Simulated `os.replace` failure | Original file & state unchanged | Verified `StorageError` raised, file unchanged | Pass |
| P07 | Repeated saves & ledger reconciliation | Valid JSON & reconciled balances | Verified across all operations | Pass |
| P08 | Launch from a different CWD | Uses project-relative `BASE_DIR` | Subprocess from temp CWD resolved `PROJECT_ROOT` | Pass |
| P09 | Read exported JSON after restart | Report remains readable | Verified JSON load after restart | Pass |

---

## 5. Captured Demonstration Output (Excerpt)

The following real output was captured from running `test_section_11_4_full_cli_demonstration_and_m01_m02`:

```text
================================================================
TRANSACTION HISTORY
================================================================

Account: 10000000001 | Status: CLOSED | Current Balance: ₹0
Txn ID     Account No    Type               Amount  Balance After Date                
-------------------------------------------------------------------------------------
TXN00001   10000000001   DEPOSIT            ₹5,000         ₹5,000 2026-12-12 15:47:23 
TXN00002   10000000001   WITHDRAWAL         ₹1,200         ₹3,800 2026-12-12 15:47:23 
TXN00003   10000000001   WITHDRAWAL         ₹3,800             ₹0 2026-12-12 15:47:23 

================================================================
TOTAL WITHDRAWALS REPORT (All Customers)
================================================================
Generated At: 2026-12-12 15:47:23

Total Successful Withdrawals Count: 2
Total Withdrawals Amount: ₹5,000
[Success] Report exported to: ...\reports\total_withdrawals_all_20261212_154723.json
```
