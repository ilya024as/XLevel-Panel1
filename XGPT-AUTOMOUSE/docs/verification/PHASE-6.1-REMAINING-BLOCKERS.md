# XGPT AUTOMOUSE — Phase 6.1 Remaining Blockers & Physical Limitations

**Date:** 2026-12-30  

---

## 1. Disclosed Environment Blockers

1. **Android Hardware-Backed Keystore in Termux Userspace:**
   - Termux / PRoot userspace does not provide direct POSIX bindings to Android's KeyStore hardware enclave without native NDK Java bridge.
   - **Status:** Documented limitation. The safest feasible storage (`.secrets.json` with POSIX `0600` permissions owned by Termux user) is implemented.
2. **Cloud Sandbox Physical Hardware:**
   - In this cloud Debian virtual machine, there is no attached POCO X7 Pro or running Shizuku daemon.
   - **Status:** `NOT_TESTED` in cloud sandbox / Ready for live execution via `xgpt doctor` on the physical device.
3. **Public FreeToken Egress Whitelist:**
   - Cloud sandbox network limits external egress. Once run on the user's phone or local network, FreeToken connects directly to local or configured remote instances.
