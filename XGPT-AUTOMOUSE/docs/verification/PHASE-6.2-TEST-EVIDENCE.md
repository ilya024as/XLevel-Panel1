# XGPT AUTOMOUSE — Phase 6.2 Test Evidence Summary

**Date:** 2026-12-30  
**Command:** `python3 -m unittest discover -s tests -p "test_*.py"`  

---

## 1. Test Execution Metrics (42 Units Total)

| Test Module | Unit Count | Result | Scope Covered |
| :--- | :--- | :--- | :--- |
| `tests/test_core.py` | 5 | **PASS** | Normalization, Intent classification, Capability registry |
| `tests/test_phase2.py` | 9 | **PASS** | SQLite WAL persistence, Concurrency, Backup/Rollback, Auditing |
| `tests/test_persian_eval.py` | 1 | **PASS** | 16 Persian dialect and intent scenarios (100% accuracy) |
| `tests/test_persian_phase3.py` | 1 | **PASS** | 13 Advanced Persian colloquial & compound scenarios (100% accuracy) |
| `tests/test_server_api.py` | 6 | **PASS** | Greeting, Capabilities, Health, Chat API, Path validation |
| `tests/test_security_redteam.py` | 4 | **PASS** | Destructive command blocking, Symlink escape defense |
| `tests/test_deployment.py` | 4 | **PASS** | Clean install, Idempotence, Doctor execution, Server traversal |
| `tests/test_phase6_ui.py` | 5 | **PASS** | Interactive PTY, FreeToken configuration & masking, Workspace CRUD |
| `tests/test_phase6_1_hardening.py` | 4 | **PASS** | SecretStore 0600 mode, Terminal 128-bit tokens, Cross-Origin rejection |
| `tests/test_phase6_2_deployment.py` | 3 | **PASS** | Diagnostic token integrity, 0600 Backup/Restore, Settings preservation |
| **Total** | **42** | **PASS** | **100% Passing (0 Failures, 0 Errors)** |

---

## 2. Test Output

```text
Ran 42 tests in 18.280s

OK
```
