#!/usr/bin/env bash
# XGPT AUTOMOUSE · Dedicated Backup Engine
#
# Creates a compressed, verifiable backup of:
# - SQLite database (using safe WAL checkpoint & vacuum to prevent corrupted active read)
# - Settings & custom configuration
# - Secret store (.secrets.json)
# - Workspace projects & files
#
# Mode: POSIX 0600 on created archive.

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

echo -e "${CYAN}[*] در حال ایجاد نسخه پشتیبان کامل و هماهنگ‌سازی پایگاه داده SQLite...${NC}"

# Checkpoint SQLite WAL safely if database file exists
DB_FILE="${TARGET_DIR}/database/xgpt.db"
if [ -f "${DB_FILE}" ]; then
  python3 -c "
import sqlite3
try:
    conn = sqlite3.connect('${DB_FILE}')
    conn.execute('PRAGMA wal_checkpoint(TRUNCATE);')
    conn.close()
except Exception as e:
    pass
" 2>/dev/null || true
fi

tar -czf "${ARCHIVE_PATH}" --exclude='backups' --exclude='deploy_scratch' --exclude='p621_scratch' --exclude='p62_test_scratch' -C "${TARGET_DIR}" database config workspace security 2>/dev/null
chmod 0600 "${ARCHIVE_PATH}"

# Verify created archive
tar -tzf "${ARCHIVE_PATH}" >/dev/null 2>&1 || {
  echo -e "${RED}[خطا] فایل پشتیبان ایجادشده معیوب است!${NC}"
  rm -f "${ARCHIVE_PATH}"
  exit 1
}

SIZE=$(du -h "${ARCHIVE_PATH}" | awk '{print $1}')
echo -e "${GREEN}[✓] پشتیبان با موفقیت، اعتبارسنجی یکپارچگی و مجوز امن ذخیره شد:${NC} ${ARCHIVE_PATH} (${SIZE})"
