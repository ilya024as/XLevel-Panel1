# XGPT AUTOMOUSE — Phase 6 Test Evidence

**Date:** 2026-12-30  
**Runner:** `python3 -m unittest discover -s tests -p "test_*.py"`  

---

## 1. Test Suite Breakdown

| Suite | Tests Run | Status | Coverage |
| :--- | :--- | :--- | :--- |
| `tests/test_core.py` | 5 | **PASS** | Normalization, Intent, Gateway execution, Registry |
| `tests/test_phase2.py` | 9 | **PASS** | SQLite persistence, Concurrency, Diagnostics rollback, Audit log |
| `tests/test_persian_eval.py` | 1 (16 prompts) | **PASS** | 100% accuracy on Phase 2 Persian benchmark |
| `tests/test_persian_phase3.py` | 1 (13 prompts) | **PASS** | 100% accuracy on Phase 3 Persian engineering benchmark |
| `tests/test_server_api.py` | 6 | **PASS** | Server lifecycle, Health, Greeting, Chat, Terminal block, 404 |
| `tests/test_security_redteam.py` | 4 | **PASS** | `rm -rf /`, `rm -rf /home`, `mkfs`, Symlink escape, Path traversal |
| `tests/test_deployment.py` | 4 | **PASS** | Clean install, Idempotent re-install, Backup/Restore, Static server path containment |
| `tests/test_phase6_ui.py` | 5 | **PASS** | Conversations lifecycle, PTY terminal spawn/write/read/kill, FreeToken provider masking & save, Workspace file read/write, Workspace traversal rejection |
| **Total** | **35 Units** | **PASS** | **100% Passing (0 Failures, 0 Errors)** |

---

## 2. Raw Terminal Output

```text
Ran 35 tests in 11.461s

OK
```
