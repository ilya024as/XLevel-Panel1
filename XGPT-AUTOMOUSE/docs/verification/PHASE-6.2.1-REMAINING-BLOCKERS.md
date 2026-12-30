# XGPT AUTOMOUSE — Phase 6.2.1 Remaining Blockers & Platform Limits

**Date:** 2026-12-30  

---

## 1. Disclosed Device-Specific Blockers & Constraints

1. **Remote Cloud VM vs Physical POCO X7 Pro:**
   - The development and verification environment is an x86_64 Debian cloud container without an attached physical Android handset.
   - **Status:** All Android/Termux hardware inspections in `scripts/device_diagnostic.py` report `NOT_TESTED` or `Linux Environment`. Physical execution is handled via `xgpt doctor` on the device.
2. **Android Keystore JNI Bindings in Termux:**
   - Termux / PRoot environment does not offer direct hardware enclave JNI bindings without native Android bridge software.
   - **Status:** Handled via POSIX 0600 mode on `.secrets.json` and restricted backup archives.
3. **HyperOS Background Execution Limits:**
   - Termux background execution may be killed by Xiaomi HyperOS RAM managers unless battery optimization is disabled and `termux-wake-lock` is enabled.
   - **Status:** Documented in `docs/INSTALL-TERMUX.md`.
