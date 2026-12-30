#!/usr/bin/env bash
# XGPT AUTOMOUSE · Dedicated Restore Engine
#
# Safely restores application state from a selected backup archive.
# Verifies archive integrity before restoration.

set -e

CYAN='\033[0;36m'
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

TARGET_DIR="${2:-${HOME}/work/XGPT-AUTOMOUSE}"
ARCHIVE_PATH="$1"

if [ -z "${ARCHIVE_PATH}" ]; then
  echo -e "${YELLOW}استفاده: ./installer/restore.sh <مسیر_فایل_پشتیبان.tar.gz>${NC}"
  echo -e "آخرین فایل‌های پشتیبان موجود در ${TARGET_DIR}/backups/:"
  ls -lh "${TARGET_DIR}/backups/"*.tar.gz 2>/dev/null || echo "هیچ فایلی یافت نشد."
  exit 1
fi

if [ ! -f "${ARCHIVE_PATH}" ]; then
  echo -e "${RED}[خطا] فایل پشتیبان مشخص‌شده وجود ندارد: ${ARCHIVE_PATH}${NC}"
  exit 1
fi

echo -e "${CYAN}[*] در حال بررسی سلامت آرشیو...${NC}"
tar -tzf "${ARCHIVE_PATH}" >/dev/null 2>&1 || {
  echo -e "${RED}[خطا] فایل آرشیو معتبر یا سالم نیست!${NC}"
  exit 1
}

echo -e "${CYAN}[*] در حال بازگردانی اطلاعات از آرشیو پشتیبان...${NC}"
tar -xzf "${ARCHIVE_PATH}" -C "${TARGET_DIR}"

echo -e "${GREEN}[✓] بازگردانی اطلاعات با موفقیت انجام شد.${NC}"
