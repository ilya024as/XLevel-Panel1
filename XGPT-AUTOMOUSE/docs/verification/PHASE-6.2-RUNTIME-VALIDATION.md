# XGPT AUTOMOUSE — Phase 6.2 Runtime Lifecycle & Validation

**Date:** 2026-12-30  
**Runtime Manager:** `scripts/xgpt` / `xgpt`  

---

## 1. Supported Command Interface

| Command | Purpose | Real Functional Behavior |
| :--- | :--- | :--- |
| `xgpt install [dir]` | Product Installation | Deploys files safely without clobbering user databases or configs. |
| `xgpt start` | Background Startup | Starts server in background, binds to `127.0.0.1:8080`, and polls `/api/system/health` until ready. |
| `xgpt stop` | Graceful Shutdown | Sends SIGTERM to owned PID, waits up to 5s, falls back to SIGKILL, and clears PID file. |
| `xgpt restart` | Safe Restart | Sequence: graceful stop -> 0.5s pause -> start with health readiness check. |
| `xgpt status` | Process Audit | Checks if PID is alive and running `main.py`, reports port, PID, and log path. |
| `xgpt health` | Endpoint Check | Queries `http://127.0.0.1:8080/api/system/health` and verifies JSON response. |
| `xgpt logs [n]` | Log Stream | Tails the last `n` lines of `runtime/xgpt.log` (default 30 lines). |
| `xgpt doctor` | Device Diagnostics | Executes `scripts/device_diagnostic.py` and produces standardized report. |
| `xgpt test` | Test Execution | Discovers and runs all 42 automated unit and integration tests. |
| `xgpt backup` | State Preservation | Creates compressed archive with POSIX 0600 mode for database, config, secrets, and workspace. |
| `xgpt restore <tar.gz>` | Non-Destructive Restore | Verifies archive integrity with `tar -tzf` before extracting to target. |
| `xgpt upgrade` | Application Upgrade | Backs up existing state, pulls updates, runs self-tests, and rolls back if tests fail. |
| `xgpt repair` | Self-Repair | Cleans stale PID files, rebuilds `.venv`, validates SQLite WAL mode, and verifies tests. |
| `xgpt version` | Version Display | Prints version (`1.0.0-phase6.2`) and Git commit SHA. |
