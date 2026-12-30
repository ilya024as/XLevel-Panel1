#!/usr/bin/env bash
# XGPT AUTOMOUSE · Dedicated Secure Restore Engine
#
# Delegates archive parsing and unpack validation to installer/safe_restore.py
# Enforces strict traversal prevention, symlink check, staging isolation, and pre-restore backup.

set -e

CYAN='\033[0;36m'
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ARCHIVE_PATH="$1"
TARGET_DIR="${2:-${HOME}/work/XGPT-AUTOMOUSE}"

if [ -z "${ARCHIVE_PATH}" ]; then
  echo -e "${YELLOW}استفاده: ./installer/restore.sh <مسیر_فایل_پشتیبان.tar.gz> [مسیر_مقصد]${NC}"
  echo -e "آخرین فایل‌های پشتیبان موجود در ${TARGET_DIR}/backups/:"
  ls -lh "${TARGET_DIR}/backups/"*.tar.gz 2>/dev/null || echo "هیچ فایلی یافت نشد."
  exit 1
fi

if [ ! -f "${ARCHIVE_PATH}" ]; then
  echo -e "${RED}[خطا] فایل پشتیبان مشخص‌شده وجود ندارد: ${ARCHIVE_PATH}${NC}"
  exit 1
fi

echo -e "${CYAN}==================================================================${NC}"
echo -e "${CYAN}  XGPT AUTOMOUSE — بازگردانی ایمن با بازرسی ضد نفوذ (Secure Restore)${NC}"
echo -e "${CYAN}==================================================================${NC}"

# Find python interpreter
PYTHON_BIN="${TARGET_DIR}/.venv/bin/python3"
if [ ! -f "${PYTHON_BIN}" ]; then
  PYTHON_BIN="python3"
fi

"${PYTHON_BIN}" "${SCRIPT_DIR}/safe_restore.py" "${ARCHIVE_PATH}" "${TARGET_DIR}"
