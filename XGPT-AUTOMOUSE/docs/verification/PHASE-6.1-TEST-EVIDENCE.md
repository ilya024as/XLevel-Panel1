# XGPT AUTOMOUSE — Phase 6.1 Test Evidence

**Date:** 2026-12-30  
**Test Discovery Command:** `python3 -m unittest discover -s tests -p "test_*.py"`  

---

## 1. Test Suite Results (39 Total Units)

| Suite File | Tests | Outcome | Focus Area |
| :--- | :--- | :--- | :--- |
| `test_core.py` | 5 | **PASS** | Persian normalization, Intent detection, Capability registry, Safe/forbidden commands |
| `test_phase2.py` | 9 | **PASS** | SQLite persistence, Multi-threaded concurrency, Diagnostics backup/rollback, Audit log |
| `test_persian_eval.py` | 1 | **PASS** | 16-scenario Persian engineering benchmark (100% accuracy) |
| `test_persian_phase3.py` | 1 | **PASS** | 13-scenario advanced colloquial, technical, and compound benchmark (100% accuracy) |
| `test_server_api.py` | 6 | **PASS** | Health API, Greeting API, Capabilities API, Chat API, Terminal exec rejection, 404 handling |
| `test_security_redteam.py` | 4 | **PASS** | Destructive command blocking (`rm -rf /`, `mkfs`), Symlink escape rejection, Path traversal rejection |
| `test_deployment.py` | 4 | **PASS** | Clean install, Idempotent re-install, Backup and restore, Static server traversal defense |
| `test_phase6_ui.py` | 5 | **PASS** | Conversation lifecycle, Interactive PTY spawn/write/read/kill, FreeToken provider save & masking, Workspace read/write |
| `test_phase6_1_hardening.py` | 4 | **PASS** | SecretStore 0600 mode and placeholder preservation, Terminal token entropy and input bounding, Cross-origin CSRF defense, Workspace symlink escape blocking |
| **Total** | **39** | **PASS** | **100% Passing (0 Failures, 0 Errors)** |

---

## 2. Terminal Output

```text
Ran 39 tests in 15.755s

OK
```
