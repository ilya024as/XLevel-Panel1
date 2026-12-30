# XGPT AUTOMOUSE — Phase 6.2.1 Installer & Dependency Integrity

**Date:** 2026-12-30  
**Installer:** `installer/install.sh`  

---

## 1. Non-Destructive Code & Data Synchronization

1. **Pre-Install Rollback Snapshot:** If the target directory already contains user databases or configuration, a compressed snapshot is created in `backups/pre_install_<timestamp>.tar.gz` with POSIX 0600 mode.
2. **Selective Non-Destructive Sync:**
   - Directories (`core`, `apps`, `runtime`, `orchestration`, `security`, `tests`, `docs`, `scripts`, `installer`) are updated without clobbering user workspace projects or custom files.
   - `config/settings.json` and `config/.secrets.json` are preserved untouched if already present.
   - SQLite databases in `database/` are never overwritten.
3. **Dependency & Import Verification:**
   - Validates Python standard library dependencies (`sqlite3`, `pty`, `select`, `json`, `urllib.request`, `threading`).
   - Verifies `.venv` isolation.
4. **Full Test Gate:**
   - Runs full discovery of automated test suites (`test_*.py`) before declaring installation success.
