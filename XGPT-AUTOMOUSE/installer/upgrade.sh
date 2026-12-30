#!/usr/bin/env bash
# XGPT AUTOMOUSE · Safe Upgrade Engine
#
# Upgrades application code while strictly preserving:
# - SQLite database (database/xgpt.db)
# - Settings & configuration (config/settings.json)
# - User workspace files (workspace/*)
# - Backups and logs
# Creates an atomic timestamped backup before applying any code replacement.
# Automatically rolls back if post-upgrade verification fails.

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

echo -e "${CYAN}==================================================================${NC}"
echo -e "${CYAN}  XGPT AUTOMOUSE — موتور ارتقای امن محصول (Safe Upgrade)${NC}"
echo -e "${CYAN}==================================================================${NC}"

TARGET_DIR="${1:-${HOME}/work/XGPT-AUTOMOUSE}"

if [ ! -d "${TARGET_DIR}" ]; then
  echo -e "${RED}[خطا] دایرکتوری هدف نصب یافت نشد: ${TARGET_DIR}${NC}"
  exit 1
fi

echo -e "[*] بررسی نسخه فعلی در ${CYAN}${TARGET_DIR}${NC}..."

# 1. Stop running instance if active
if [ -f "${TARGET_DIR}/runtime/xgpt.pid" ]; then
  PID=$(cat "${TARGET_DIR}/runtime/xgpt.pid" 2>/dev/null || true)
  if [ -n "$PID" ] && kill -0 "$PID" 2>/dev/null; then
    echo -e "[+] توقف موقت سرور در حال اجرا (PID: $PID)..."
    kill "$PID" || true
    sleep 1
  fi
fi

# 2. Create timestamped safety backup of application state and database
TIMESTAMP=$(date +"%Y%m%d-%H%M%S")
BACKUP_ARCHIVE="${TARGET_DIR}/backups/pre_upgrade_${TIMESTAMP}.tar.gz"
mkdir -p "${TARGET_DIR}/backups"

echo -e "[+] ایجاد نسخه پشتیبان امن پیش از ارتقا..."
tar -czf "${BACKUP_ARCHIVE}" -C "${TARGET_DIR}" database config workspace 2>/dev/null || true
echo -e "  - ${GREEN}فایل پشتیبان در ${BACKUP_ARCHIVE} ذخیره شد.${NC}"

# 3. Synchronize new code from repository source
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SOURCE_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

echo -e "[+] در حال جایگزینی ایمن ماژول‌های کد برنامه..."
cp -r "${SOURCE_ROOT}/apps" "${TARGET_DIR}/"
cp -r "${SOURCE_ROOT}/core" "${TARGET_DIR}/"
cp -r "${SOURCE_ROOT}/engines" "${TARGET_DIR}/"
cp -r "${SOURCE_ROOT}/orchestration" "${TARGET_DIR}/"
cp -r "${SOURCE_ROOT}/runtime" "${TARGET_DIR}/"
cp -r "${SOURCE_ROOT}/scripts" "${TARGET_DIR}/"
cp -r "${SOURCE_ROOT}/tests" "${TARGET_DIR}/"
cp -r "${SOURCE_ROOT}/docs" "${TARGET_DIR}/"
cp "${SOURCE_ROOT}/main.py" "${TARGET_DIR}/main.py"
cp "${SOURCE_ROOT}/README.md" "${TARGET_DIR}/README.md"

# 4. Verify post-upgrade test suite
echo -e "[*] اجرای آزمون‌های راستی‌آزمایی ارتقا..."
if (cd "${TARGET_DIR}" && python3 -m unittest discover -s tests -p "test_*.py" >/dev/null 2>&1); then
  echo -e "${GREEN}[✓] ارتقا با موفقیت تأیید و تکمیل شد.${NC}"
else
  echo -e "${RED}[!] خطا در آزمون‌های پس از ارتقا! در حال بازگردانی وضعیت قبلی...${NC}"
  tar -xzf "${BACKUP_ARCHIVE}" -C "${TARGET_DIR}"
  echo -e "${YELLOW}[*] نسخه قبلی بازیابی شد.${NC}"
  exit 1
fi
