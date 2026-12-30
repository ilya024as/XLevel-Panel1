# XGPT AUTOMOUSE — Phase 6.2.1 Test Evidence

**Date:** 2026-12-30  
**Command:** `python3 -m unittest discover -s tests -p "test_*.py"`  

---

## 1. Full Test Suite Coverage (47 Units Total)

| Suite File | Tests | Status | Scope |
| :--- | :--- | :--- | :--- |
| `tests/test_core.py` | 5 | **PASS** | Normalization, Intent detection, Capability registry |
| `tests/test_phase2.py` | 9 | **PASS** | SQLite WAL persistence, Concurrency, Diagnostics rollback, Auditing |
| `tests/test_persian_eval.py` | 1 | **PASS** | 16-scenario Persian benchmark (100% accuracy) |
| `tests/test_persian_phase3.py` | 1 | **PASS** | 13-scenario advanced Persian colloquial benchmark (100% accuracy) |
| `tests/test_server_api.py` | 6 | **PASS** | Health API, Greeting, Capabilities, Chat, Terminal exec blocking |
| `tests/test_security_redteam.py` | 4 | **PASS** | Destructive command blocking, Symlink escape defense |
| `tests/test_deployment.py` | 4 | **PASS** | Clean install, Idempotence, Doctor execution, Server traversal |
| `tests/test_phase6_ui.py` | 5 | **PASS** | Interactive PTY, FreeToken configuration & masking, Workspace CRUD |
| `tests/test_phase6_1_hardening.py` | 4 | **PASS** | SecretStore 0600 mode, Terminal 128-bit tokens, Cross-Origin rejection |
| `tests/test_phase6_2_deployment.py` | 3 | **PASS** | Diagnostic token integrity, 0600 Backup/Restore, Settings preservation |
| `tests/test_phase6_2_1_integrity.py` | 5 | **PASS** | Archive traversal rejection, Absolute path rejection, Symlink escape rejection, Unrelated PID ownership protection, User data preservation |
| **Total** | **47** | **PASS** | **100% Passing (0 Failures, 0 Errors)** |

---

## 2. Test Execution Output

```text
Ran 47 tests in 19.549s

OK
```
