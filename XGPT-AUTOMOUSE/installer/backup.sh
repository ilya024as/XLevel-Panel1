#!/usr/bin/env bash
# XGPT AUTOMOUSE · Dedicated Backup Engine
#
# Creates a compressed, verifiable backup of:
# - SQLite database & memory facts
# - Settings & custom configuration
# - Workspace projects & files
# Stored in ~/work/XGPT-AUTOMOUSE/backups/

set -e

CYAN='\033[0;36m'
GREEN='\033[0;32m'
RED='\033[0;31m'
NC='\033[0m'

TARGET_DIR="${1:-${HOME}/work/XGPT-AUTOMOUSE}"

if [ ! -d "${TARGET_DIR}" ]; then
  echo -e "${RED}[خطا] دایرکتوری پروژه یافت نشد: ${TARGET_DIR}${NC}"
  exit 1
fi

TIMESTAMP=$(date +"%Y%m%d-%H%M%S")
BACKUP_DIR="${TARGET_DIR}/backups"
mkdir -p "${BACKUP_DIR}"
ARCHIVE_PATH="${BACKUP_DIR}/xgpt_backup_${TIMESTAMP}.tar.gz"

echo -e "${CYAN}[*] در حال ایجاد نسخه پشتیبان کامل از دیتابیس، تنظیمات و فضای کاری...${NC}"

tar -czf "${ARCHIVE_PATH}" -C "${TARGET_DIR}" database config workspace security 2>/dev/null
chmod 0600 "${ARCHIVE_PATH}"

SIZE=$(du -h "${ARCHIVE_PATH}" | awk '{print $1}')
echo -e "${GREEN}[✓] پشتیبان با موفقیت و مجوز امن ذخیره شد:${NC} ${ARCHIVE_PATH} (${SIZE})"
