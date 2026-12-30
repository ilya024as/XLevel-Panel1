# XGPT AUTOMOUSE — Phase 6.2.1 Lifecycle & Process Ownership Verification

**Date:** 2026-12-30  
**Manager:** `scripts/xgpt`  

---

## 1. Process Identity & Ownership Protocol

The previous lifecycle management used `kill -0 $PID` blindly. On Unix/Linux and Android Termux, PID reuse can lead to signaling unrelated user or system processes if a stale PID file exists.

### Hardened Protocol Implemented:
1. **PID Syntax Validation:** Asserts PID is non-empty and entirely numeric (`^[0-9]+$`).
2. **Command-Line Verification:** Reads `/proc/$pid/cmdline` to verify the process is executing `main.py` and matches the project's root or python interpreter.
3. **Pre-Signal Re-Verification:** Ownership is re-verified immediately prior to issuing `SIGTERM` and prior to any fallback `SIGKILL`.
4. **Automated Stale Cleaning:** If the process is dead or unrelated, the stale PID file is cleaned without sending signals.
5. **Readiness Health Polling:** `xgpt start` and `xgpt restart` poll `http://127.0.0.1:8080/api/system/health` up to 20 attempts before declaring readiness.
