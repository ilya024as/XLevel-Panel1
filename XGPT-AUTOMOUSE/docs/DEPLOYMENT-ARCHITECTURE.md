# XGPT AUTOMOUSE — Mobile Deployment Architecture & Lifecycle Engine

**Date:** 2026-12-30  
**Phase:** Phase 5 — Intelligent Deployment Engine  
**Target Device:** POCO X7 Pro (Xiaomi HyperOS, Android 14/15, ARM64) · Termux & PRoot Debian  

---

## 1. Architectural Principles for Mobile Deployment

Running autonomous AI engineering environments on modern mobile devices presents unique architectural constraints:
1. **Sandboxed Android Userspace:**
   - On non-rooted devices, execution takes place inside Termux's `/data/data/com.termux/files/home` or PRoot Debian's rootfs.
   - Root permissions are never assumed. Shizuku service runs under shell UID (2000).
2. **Standard-Library First Runtime:**
   - XGPT Core operates purely on Python 3.10+ standard library modules (`sqlite3`, `http.server`, `urllib`, `pty`, `threading`, `json`).
   - Does not require complex C/C++ wheel compilation on Android ARM64, ensuring instant zero-failure installation.
3. **Isolated Virtual Environment:**
   - An isolated `.venv` is created inside `~/work/XGPT-AUTOMOUSE/.venv` to prevent conflicts with system packages or Termux pip packages.
4. **Local Network Hardening:**
   - Server binds strictly to `127.0.0.1:8080`.
   - Prevents exposing terminal or execution gateway endpoints across local Wi-Fi networks.
5. **Non-Destructive Idempotency:**
   - Re-running the installer or upgrade scripts never clobbers `config/settings.json`, `database/xgpt.db`, or user files in `workspace/`.

---

## 2. Component Structure

```text
XGPT-AUTOMOUSE/
├── installer/
│   ├── bootstrap-termux.sh   # Automated environment detection & bootstrap
│   ├── install.sh            # Safe, idempotent production installer
│   ├── upgrade.sh            # Atomic code upgrade with rollback backup
│   ├── repair.sh             # Self-healing engine for PIDs, SQLite, venv
│   ├── backup.sh             # Compressed timestamped backup generator
│   ├── restore.sh            # Verifiable archive restoration
│   └── uninstall.sh          # Safe data-preserving uninstaller
├── scripts/
│   ├── xgpt                  # Unified CLI daemon & lifecycle controller
│   └── device_diagnostic.py  # Read-only physical Android / Termux auditor
└── docs/
    └── INSTALL-TERMUX.md     # Persian deployment & operation guide
```
