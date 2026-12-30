#!/usr/bin/env bash
# XGPT AUTOMOUSE · Safe Uninstallation Script
#
# Provides user-controlled choices:
# 1. Keep data & database, remove application files
# 2. Complete uninstallation (only after explicit confirmation)

set -e

CYAN='\033[0;36m'
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

TARGET_DIR="${HOME}/work/XGPT-AUTOMOUSE"

echo -e "${RED}==================================================================${NC}"
echo -e "${RED}  XGPT AUTOMOUSE — راهنمای حذف امن برنامه (Uninstall)${NC}"
echo -e "${RED}==================================================================${NC}"

if [ ! -d "${TARGET_DIR}" ]; then
  echo -e "${YELLOW}دایرکتوری برنامه در ${TARGET_DIR} یافت نشد.${NC}"
  exit 0
fi

# Stop server if running
if [ -f "${TARGET_DIR}/runtime/xgpt.pid" ]; then
  PID=$(cat "${TARGET_DIR}/runtime/xgpt.pid" 2>/dev/null || true)
  if [ -n "$PID" ] && kill -0 "$PID" 2>/dev/null; then
    echo -e "[*] توقف سرور (PID: $PID)..."
    kill "$PID" || true
  fi
fi

# Remove launcher symlink if exists
for BIN_DIR in "${HOME}/.local/bin" "${HOME}/bin" "/data/data/com.termux/files/usr/bin"; do
  if [ -L "${BIN_DIR}/xgpt" ]; then
    rm -f "${BIN_DIR}/xgpt"
    echo -e "[+] پیوند نمادین ${BIN_DIR}/xgpt حذف شد."
  fi
done

echo -e "\n${YELLOW}گزینه‌های حذف:${NC}"
echo -e "۱) حذف کدهای برنامه و حفظ دیتابیس، تنظیمات و فضای کاری کاربر (پیشنهادی)"
echo -e "۲) خروج بدون هیچ تغییری"

# Non-interactive safe default: preserve user data
if [ -t 0 ]; then
  read -r -p "انتخاب شما (1/2): " choice
  if [ "$choice" = "1" ]; then
    echo -e "[*] در حال حذف کدهای اجرایی و حفظ اطلاعات دیتابیس و فضای کاری..."
    rm -rf "${TARGET_DIR}/core" "${TARGET_DIR}/engines" "${TARGET_DIR}/orchestration" "${TARGET_DIR}/runtime" "${TARGET_DIR}/apps" "${TARGET_DIR}/.venv"
    echo -e "${GREEN}[✓] کدهای اجرایی حذف شدند؛ فایل‌های دیتابیس و پروژه در ${TARGET_DIR}/database و workspace باقی ماندند.${NC}"
  else
    echo -e "عملیات حذف لغو شد."
  fi
else
  echo -e "اجرا در حالت غیرتعاملی — هیچ فایل کاربری حذف نشد."
fi
