# XGPT AUTOMOUSE — Phase 5 Installer & Deployment Test Evidence

**Date:** 2026-12-30  
**Test Suite:** `tests/test_deployment.py` + Full Test Suite (`tests/test_*.py`)  

---

## 1. Automated Deployment Test Results

Command:
```bash
python3 -m unittest tests/test_deployment.py
```

### Test Output:
```text
[XGPT AUTOMOUSE] Server running at http://127.0.0.1:8877
....
----------------------------------------------------------------------
Ran 4 tests in 9.951s

OK
```

### Test Breakdown:
1. `test_clean_and_repeated_installation`:
   - Installs cleanly to a staging test directory.
   - Modifies `settings.json` with a custom port (8099).
   - Re-runs installer — verifies settings and database are preserved without overwrite (**PASS**).
2. `test_backup_and_restore_scripts`:
   - Writes user file in `workspace/user_project.txt`.
   - Runs `backup.sh` to generate `.tar.gz` archive.
   - Corrupts/deletes original user file.
   - Runs `restore.sh` — proves complete restoration of file content (**PASS**).
3. `test_static_server_path_traversal_blocked`:
   - Tests HTTP request to `/../../../../etc/passwd`.
   - Server intercepts traversal outside `apps/dashboard/` and rejects with HTTP 403/404 (**PASS**).
4. `test_device_diagnostic_execution`:
   - Runs `scripts/device_diagnostic.py` and confirms JSON output contains real architecture, Android flags, and Shizuku status (**PASS**).

---

## 2. Complete Project Test Suite

Command:
```bash
python3 -m unittest discover -s tests -p "test_*.py"
```

### Raw Summary:
```text
Ran 30 tests in 11.547s

OK
```
All 30 automated test units passing with exit code 0.
