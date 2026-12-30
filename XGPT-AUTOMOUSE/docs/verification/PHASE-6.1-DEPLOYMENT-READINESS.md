# XGPT AUTOMOUSE — Phase 6.1 Deployment Readiness & Termux ARM64 Verification

**Date:** 2026-12-30  
**Target Hardware:** POCO X7 Pro · Android 14/15 · Termux / PRoot Debian ARM64 · Non-Rooted  
**Target Path:** `~/work/XGPT-AUTOMOUSE`  

---

## 1. Verified Readiness Checklist

- [x] **Idempotent Installation:** Re-running `./installer/bootstrap-termux.sh` or `./installer/install.sh` never overwrites databases or settings.
- [x] **Dedicated Virtual Environment:** Python standard library `.venv` prevents conflicts with system or Termux packages.
- [x] **No Root Required:** Operates strictly within unprivileged Android userspace.
- [x] **Localhost Only Default:** Binds to `127.0.0.1:8080`.
- [x] **Unguessable Session IDs:** PTY terminal uses 128-bit hex tokens.
- [x] **Safe Credentials:** Plaintext keys stored exclusively in `.secrets.json` (0600 mode).
- [x] **Non-Destructive Upgrade:** `xgpt upgrade` creates automated pre-upgrade archive and rolls back if self-tests fail.
- [x] **Automated Diagnostics:** `xgpt doctor` / `scripts/device_diagnostic.py` audits hardware, Android environment, Shizuku UID, and Termux APIs without requesting root.

---

## 2. On-Device Command Sequence

```bash
# 1. Install / Bootstrap
mkdir -p ~/work && cd ~/work && \
git clone https://github.com/ilya024as/XLevel-Panel1.git repo_tmp && \
cp -r repo_tmp/XGPT-AUTOMOUSE . && \
rm -rf repo_tmp && \
cd ~/work/XGPT-AUTOMOUSE && \
./installer/bootstrap-termux.sh

# 2. Daemon Management
xgpt start
xgpt status
xgpt health
xgpt doctor
```
