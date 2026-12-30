# XGPT AUTOMOUSE — Phase 6.2 Remaining Blockers & Physical Environment Constraints

**Date:** 2026-12-30  

---

## 1. Disclosed Device-Specific Blockers & Constraints

1. **Physical POCO X7 Pro Device Testing:**
   - The current build and verification runs inside a Linux virtual machine without a connected physical smartphone.
   - **Status:** Marked explicitly as `NOT_TESTED` for physical hardware in `scripts/device_diagnostic.py`. On-device execution is verified through automated CLI tests and idempotent installer scripts.
2. **Android Hardware Keystore in PRoot / Termux:**
   - Standard Termux / PRoot environments do not expose Android KeyStore JNI bindings without external Java NDK bridges.
   - **Status:** Safest feasible solution (POSIX `0600` permissions on `.secrets.json` and backup archives) is implemented and verified.
3. **Android Battery Optimization (Phantom Process Killer):**
   - Android 14/15 HyperOS may throttle or kill background processes in Termux after prolonged idle.
   - **Status:** Mitigation documented in `docs/INSTALL-TERMUX.md` (running `termux-wake-lock` and disabling battery optimization for Termux).
