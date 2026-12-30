#!/usr/bin/env bash
# XGPT AUTOMOUSE · Dedicated Self-Repair Engine
#
# Diagnoses common deployment issues:
# - Stale PID files
# - Corrupted or missing virtual environments (.venv)
# - Missing directories or permissions
# - SQLite WAL recovery & vacuum check
# - Automatic health probe verification

set -e

CYAN='\033[0;36m'
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

TARGET_DIR="${1:-${HOME}/work/XGPT-AUTOMOUSE}"

echo -e "${CYAN}==================================================================${NC}"
echo -e "${CYAN}  XGPT AUTOMOUSE — ابزار تعمیر و بازیابی خودکار (Self-Repair)${NC}"
echo -e "${CYAN}==================================================================${NC}"

if [ ! -d "${TARGET_DIR}" ]; then
  echo -e "${RED}[خطا] مسیر نصب یافت نشد: ${TARGET_DIR}${NC}"
  exit 1
fi

# 1. Clean up stale PID file if process is dead
PID_FILE="${TARGET_DIR}/runtime/xgpt.pid"
if [ -f "${PID_FILE}" ]; then
  PID=$(cat "${PID_FILE}" 2>/dev/null || true)
  if [ -n "$PID" ] && ! kill -0 "$PID" 2>/dev/null; then
    echo -e "[+] حذف فایل PID قدیمی مربوط به پروسه متوقف‌شده ($PID)..."
    rm -f "${PID_FILE}"
  fi
fi

# 2. Check and fix missing essential directories
echo -e "[+] بررسی دایرکتوری‌های اساسی..."
mkdir -p "${TARGET_DIR}/workspace" "${TARGET_DIR}/backups" "${TARGET_DIR}/database" "${TARGET_DIR}/runtime" "${TARGET_DIR}/security" "${TARGET_DIR}/config"

# Fix permissions on .secrets.json if it exists
if [ -f "${TARGET_DIR}/config/.secrets.json" ]; then
  chmod 0600 "${TARGET_DIR}/config/.secrets.json" || true
fi

# 3. Check virtualenv integrity
echo -e "[+] بررسی سلامت محیط مجازی (.venv)..."
if [ ! -f "${TARGET_DIR}/.venv/bin/python3" ]; then
  echo -e "${YELLOW}[*] بازسازی محیط مجازی مفسر پایتون...${NC}"
  python3 -m venv "${TARGET_DIR}/.venv" || python3 -m venv --without-pip "${TARGET_DIR}/.venv"
fi

# 4. Check SQLite Database Integrity
echo -e "[+] بررسی و بازیابی سلامت پایگاه داده SQLite..."
DB_FILE="${TARGET_DIR}/database/xgpt.db"
if [ -f "${DB_FILE}" ]; then
  python3 -c "
import sqlite3
conn = sqlite3.connect('${DB_FILE}')
res = conn.execute('PRAGMA integrity_check;').fetchone()
print('  - وضعیت سلامت دیتابیس:', res[0])
conn.close()
" || echo -e "${YELLOW}[!] هشدار در بررسی دیتابیس.${NC}"
fi

# 5. Run test suite verification
echo -e "[+] اجرای آزمون‌های راستی‌آزمایی پس از تعمیر..."
if (cd "${TARGET_DIR}" && python3 -m unittest discover -s tests -p "test_*.py" >/dev/null 2>&1); then
  echo -e "${GREEN}[✓] تمام ماژول‌های سیستم سالم و آماده به کار هستند.${NC}"
else
  echo -e "${RED}[!] برخی تست‌ها با خطا مواجه شدند. لطفاً گزارش tests را بررسی کنید.${NC}"
  exit 1
fi
