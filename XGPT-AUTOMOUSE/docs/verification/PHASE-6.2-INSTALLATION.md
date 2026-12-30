# XGPT AUTOMOUSE — Phase 6.2 Installation & Deployment Architecture

**Date:** 2026-12-30  
**Target Environment:** Android (POCO X7 Pro) · Termux / Debian ARM64 PRoot · Non-Rooted  
**Target Path:** `~/work/XGPT-AUTOMOUSE`  

---

## 1. Idempotent & Non-Destructive Installation Flow

The installer (`installer/install.sh`) and bootstrap (`installer/bootstrap-termux.sh`) adhere to strict safety principles:
1. **Zero Data Loss:** When installing or updating to `~/work/XGPT-AUTOMOUSE`, existing user databases (`database/xgpt.db`), configuration files (`config/settings.json`), and isolated credentials (`config/.secrets.json`) are detected and preserved.
2. **Dedicated Virtual Environment:** Installs dependencies inside `.venv/bin/python3` using standard library `venv`, avoiding pollution of Termux or Debian system environments.
3. **No Root Requirement:** Operates entirely within standard unprivileged Android user space (`u0_a...`).
4. **Reproducible Launching:** Creates symlinks to `./scripts/xgpt` in user `PATH` (`~/.local/bin/xgpt`, `~/bin/xgpt`, or Termux `/data/data/com.termux/files/usr/bin/xgpt`).

---

## 2. On-Device Installation Commands

```bash
# Clone or update repository
mkdir -p ~/work && cd ~/work
git clone https://github.com/ilya024as/XLevel-Panel1.git repo_tmp
cp -r repo_tmp/XGPT-AUTOMOUSE .
rm -rf repo_tmp
cd ~/work/XGPT-AUTOMOUSE

# Execute installer
./installer/install.sh
```
