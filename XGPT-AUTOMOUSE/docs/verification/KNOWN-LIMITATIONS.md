# XGPT AUTOMOUSE — Known Limitations & Boundaries

**Date:** 2026-12-30  

---

## 1. Android Environment Limitations

1. **Non-Rooted Android Restrictions:**
   - Linux processes inside Termux / PRoot cannot modify Android system partitions (`/system`, `/vendor`).
   - Android 14+ Phantom Process Killer: Heavy compilation or long-running background tasks may be throttled by Android OS if Termux battery optimization is not set to "Unrestricted".
2. **Shizuku Security Boundary:**
   - Shizuku provides ADB/shell-level permissions (`UID 2000`), not root (`UID 0`).
   - System settings modifications remain bounded by Android permissions.
3. **Accessibility Services:**
   - Accessibility integration requires manual user toggle in Android Settings > Accessibility. It cannot be enabled automatically from Termux.

---

## 2. Model & Network Boundaries

1. **FreeToken Network Requirement:**
   - In environments with restricted internet egress, FreeToken must run locally (e.g. `127.0.0.1:3000`) or point to an accessible provider endpoint.
2. **OpenCode Non-Interactive Execution:**
   - Code generation tasks require configured provider credentials in `~/.config/opencode/opencode.json`.
