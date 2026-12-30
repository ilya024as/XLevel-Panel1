# XGPT AUTOMOUSE — Test Execution Evidence & Verification Results

**Date:** 2026-12-30  
**Test Suite:** `tests/test_core.py`, `tests/test_phase2.py`, `tests/test_persian_eval.py`, `tests/test_server_api.py`  
**Environment:** Linux Debian 12 (bookworm) x86_64, Python 3.11.2, SQLite 3.40.1  
**Runner Command:** `python3 -m unittest discover -s tests -p "test_*.py"`  

---

## 1. Summary of Test Execution

| Test Category | Number of Tests | Status | Exit Code | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **Persian Normalization & Typos** | 2 | **PASS** | 0 | Arabic char unification, harakat removal, ZWNJ, phonetic typos |
| **Persian Intent & Multi-Step** | 4 | **PASS** | 0 | Single and compound intent decomposition |
| **Persian Intelligence Benchmark** | 16 Prompts | **PASS** | 0 | 100% accuracy on real-world engineering prompt dataset |
| **SQLite Persistence Across Restart** | 1 | **PASS** | 0 | Proves data retained after connection closure & process reopen |
| **Concurrent Database Operations** | 1 | **PASS** | 0 | 4 concurrent threads, 60 insert operations, 0 locked errors |
| **Capability State Transitions** | 1 | **PASS** | 0 | `NOT_TESTED` -> `FAILED` -> `AVAILABLE` with verified event log |
| **Audit Log Integrity** | 1 | **PASS** | 0 | Verifies action, target, risk tier, and detail persistence |
| **Gateway Policy & Security** | 2 | **PASS** | 0 | Strictly blocks `rm -rf /`, requires approval for elevated risk |
| **Model Router Loop Guard** | 1 | **PASS** | 0 | Prevents recursive calls where XGPT delegates XGPT to OpenCode |
| **Diagnostics & Backup Rollback** | 1 | **PASS** | 0 | Creates timestamped backup, safely rolls back on failure |
| **Server Lifecycle & Health API** | 1 | **PASS** | 0 | Verifies `GET /api/system/health` reports live metrics |
| **Server Greeting API** | 1 | **PASS** | 0 | Verifies `GET /api/greeting` returns evidence-based RTL greeting |
| **Server Capabilities API** | 1 | **PASS** | 0 | Verifies `GET /api/capabilities` delivers structured JSON array |
| **Server Chat API** | 1 | **PASS** | 0 | Verifies `POST /api/chat` with Persian natural language |
| **Server Forbidden Terminal Block** | 1 | **PASS** | 0 | Verifies `POST /api/terminal/exec` returns HTTP 400 on violations |
| **Server 404 Resilience** | 1 | **PASS** | 0 | Verifies invalid URLs return proper HTTP 404 Not Found |
| **Total Tests Run** | **21 Units** | **PASS** | **0** | **All 21 tests passed cleanly** |

---

## 2. Raw Test Execution Output

```text
...............
----------------------------------------------------------------------
Persian Intelligence Benchmark: 16/16 passed (100.0%)
[XGPT AUTOMOUSE] Server running at http://127.0.0.1:8899
127.0.0.1 - - [30/Dec/2026 03:56:47] code 404, message Not Found
127.0.0.1 - - [30/Dec/2026 03:56:47] "GET /api/non_existent_endpoint HTTP/1.1" 404 -
.127.0.0.1 - - [30/Dec/2026 03:56:47] "GET /api/capabilities HTTP/1.1" 200 -
.127.0.0.1 - - [30/Dec/2026 03:56:47] "POST /api/chat HTTP/1.1" 200 -
.127.0.0.1 - - [30/Dec/2026 03:56:47] "GET /api/greeting HTTP/1.1" 200 -
.127.0.0.1 - - [30/Dec/2026 03:56:47] "GET /api/system/health HTTP/1.1" 200 -
.127.0.0.1 - - [30/Dec/2026 03:56:47] "POST /api/terminal/exec HTTP/1.1" 400 -
.
----------------------------------------------------------------------
Ran 21 tests in 1.561s

OK
```
