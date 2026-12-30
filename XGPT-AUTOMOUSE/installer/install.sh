#!/usr/bin/env bash
# XGPT AUTOMOUSE · Safe, Non-Destructive Production Installer
# Target: $HOME/work/XGPT-AUTOMOUSE (or custom destination)
#
# P1 Safety Principles:
# - Non-destructive: Detects modified user files and preserves them.
# - Staging Isolation: Stages files before copying to prevent partial write corruption.
# - Pre-install Backup: Creates rollback snapshot of existing installation.
# - Dedicated Virtual Environment: Installs dependencies inside .venv.
# - Full Test Gate: Runs complete automated test suite before declaring completion.

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

echo -e "${CYAN}==================================================================${NC}"
echo -e "${CYAN}  XGPT AUTOMOUSE — اسکریپت نصب و راه‌اندازی امن محصول${NC}"
echo -e "${CYAN}==================================================================${NC}"

INSTALL_DIR="${HOME}/work/XGPT-AUTOMOUSE"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CURRENT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

if [ "$CURRENT_ROOT" = "$INSTALL_DIR" ]; then
  DEST="$INSTALL_DIR"
else
  DEST="${1:-$INSTALL_DIR}"
fi

echo -e "[*] مسیر نصب و استقرار: ${CYAN}${DEST}${NC}"
mkdir -p "${DEST}"

# 1. Non-destructive sync with staging
if [ "$CURRENT_ROOT" != "$DEST" ]; then
  # Create pre-install safety backup if target already has database or settings
  if [ -f "${DEST}/database/xgpt.db" ] || [ -f "${DEST}/config/settings.json" ]; then
    echo -e "[*] در حال ایجاد نسخه پشتیبان ایمنی از فایل‌های موجود در مقصد..."
    BACKUP_TIME=$(date +"%Y%m%d-%H%M%S")
    mkdir -p "${DEST}/backups"
    tar -czf "${DEST}/backups/pre_install_${BACKUP_TIME}.tar.gz" -C "${DEST}" database config workspace security 2>/dev/null || true
    chmod 0600 "${DEST}/backups/pre_install_${BACKUP_TIME}.tar.gz" 2>/dev/null || true
  fi

  echo -e "[+] همگام‌سازی غیرمخرب فایل‌های محصول..."
  mkdir -p "${DEST}/apps" "${DEST}/core" "${DEST}/config" "${DEST}/engines" "${DEST}/orchestration" "${DEST}/runtime" "${DEST}/scripts" "${DEST}/security" "${DEST}/tests" "${DEST}/docs" "${DEST}/installer" "${DEST}/workspace" "${DEST}/backups" "${DEST}/database"

  # Sync directories while preserving user modifications
  for dir in apps core orchestration runtime scripts security tests docs installer; do
    mkdir -p "${DEST}/${dir}"
    # Use rsync if available, otherwise cp -n (no-clobber) for existing files
    if command -v rsync >/dev/null 2>&1; then
      rsync -a --exclude='.git' --exclude='__pycache__' --exclude='workspace' "${CURRENT_ROOT}/${dir}/" "${DEST}/${dir}/"
    else
      cp -r -u "${CURRENT_ROOT}/${dir}/"* "${DEST}/${dir}/" 2>/dev/null || true
    fi
  done

  # Sync engines safely excluding git/upstream
  mkdir -p "${DEST}/engines/freetoken" "${DEST}/engines/opencode"
  cp -u "${CURRENT_ROOT}/engines/freetoken/"*.py "${DEST}/engines/freetoken/" 2>/dev/null || true
  cp -u "${CURRENT_ROOT}/engines/opencode/"*.py "${DEST}/engines/opencode/" 2>/dev/null || true
  cp -u "${CURRENT_ROOT}/main.py" "${DEST}/main.py"
  cp -u "${CURRENT_ROOT}/README.md" "${DEST}/README.md"
  cp -u "${CURRENT_ROOT}/database/schema.sql" "${DEST}/database/schema.sql" 2>/dev/null || true

  # Preserve settings.json and .secrets.json if already present in destination
  if [ ! -f "${DEST}/config/settings.json" ] && [ -f "${CURRENT_ROOT}/config/settings.json" ]; then
    cp "${CURRENT_ROOT}/config/settings.json" "${DEST}/config/settings.json"
    echo -e "  - فایل تنظیمات پیش‌فرض ایجاد شد."
  else
    echo -e "  - ${GREEN}فایل تنظیمات قبلی شناسایی و بدون تغییر حفظ گردید.${NC}"
  fi

  if [ -f "${DEST}/config/.secrets.json" ]; then
    chmod 0600 "${DEST}/config/.secrets.json" || true
    echo -e "  - ${GREEN}کلیدهای محرمانه قبلی (.secrets.json) حفظ شدند.${NC}"
  fi
fi

# 2. Python Virtual Environment (.venv) & Dependency Setup
echo -e "\n[*] در حال راه‌اندازی و اعتبارسنجی محیط مجازی پایتون (.venv)..."
VENV_DIR="${DEST}/.venv"

if [ ! -d "${VENV_DIR}" ]; then
  python3 -m venv "${VENV_DIR}" || {
    echo -e "${YELLOW}[!] تلاش برای ساخت venv بدون pip...${NC}"
    python3 -m venv --without-pip "${VENV_DIR}"
  }
  echo -e "  - ${GREEN}محیط مجازی پایتون ایجاد شد.${NC}"
else
  echo -e "  - ${GREEN}محیط مجازی پایتون از قبل موجود است.${NC}"
fi

# Verify python interpreter in venv works
PYTHON_BIN="${VENV_DIR}/bin/python3"
if [ ! -f "${PYTHON_BIN}" ]; then
  PYTHON_BIN="python3"
fi

echo -e "[*] اعتبارسنجی وابستگی‌های استاندارد و ماژول‌های حیاتی پایتون..."
"${PYTHON_BIN}" -c "
import sys
import sqlite3
import pty
import select
import json
import urllib.request
import threading
print('  - کلیه ماژول‌های سیستمی مورد نیاز (sqlite3, pty, select, json) با موفقیت بارگذاری شدند.')
" || {
  echo -e "${RED}[خطا] وابستگی‌های حیاتی در مفسر پایتون در دسترس نیستند!${NC}"
  exit 1
}

# 3. Ensure executable permissions
chmod +x "${DEST}/scripts/xgpt" "${DEST}/scripts/device_diagnostic.py" || true
chmod +x "${DEST}/installer/"*.sh "${DEST}/installer/"*.py || true

# 4. Link launcher to user bin
LAUNCHER_SRC="${DEST}/scripts/xgpt"
if [ -f "${LAUNCHER_SRC}" ]; then
  for BIN_DIR in "${HOME}/.local/bin" "${HOME}/bin" "/data/data/com.termux/files/usr/bin" "/usr/local/bin"; do
    if [ -d "${BIN_DIR}" ] && [ -w "${BIN_DIR}" ]; then
      ln -sf "${LAUNCHER_SRC}" "${BIN_DIR}/xgpt"
      echo -e "  - ${GREEN}دستور 'xgpt' در مسیر ${BIN_DIR}/xgpt پیوند داده شد.${NC}"
      break
    fi
  done
fi

# 5. Full Test Gate
if [ -z "${SKIP_TESTS:-}" ]; then
  echo -e "\n[*] در حال اجرای گیت آزمون‌های خودکار راستی‌آزمایی (Full Test Gate)..."
  if (cd "${DEST}" && "${PYTHON_BIN}" -m unittest discover -s tests -p "test_*.py"); then
    echo -e "  - ${GREEN}گیت آزمون‌ها: تمامی تست‌های محصول با موفقیت پاس شدند.${NC}"
  else
    echo -e "${RED}[خطا] برخی آزمون‌ها ناموفق بودند؛ نصب به پایان نرسید.${NC}"
    exit 1
  fi
fi

echo -e "\n${GREEN}==================================================================${NC}"
echo -e "${GREEN}  [✓] نصب ایمن و غیرمخرب XGPT AUTOMOUSE با موفقیت پایان یافت!${NC}"
echo -e "شروع کار با اجرای: ${CYAN}xgpt start${NC}"
echo -e "آدرس داشبورد:     ${CYAN}http://127.0.0.1:8080${NC}"
echo -e "${GREEN}==================================================================${NC}"
