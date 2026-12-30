#!/usr/bin/env bash
# XGPT AUTOMOUSE · Termux & Android Bootstrap Launcher
#
# Detects: Termux, Debian PRoot, Architecture, Python3, Git, Node.
# Prepares: Working directory ~/work/XGPT-AUTOMOUSE, Python virtual environment.
# Never assumes sudo, root, or modifies system partitions.
# Outputs all feedback in clear Persian.

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

echo -e "${CYAN}==================================================================${NC}"
echo -e "${CYAN}  XGPT AUTOMOUSE — راه‌انداز هوشمند محیط اندروید و ترموکس (Bootstrap)${NC}"
echo -e "${CYAN}==================================================================${NC}"

echo -e "[*] در حال بررسی محیط اجرای سیستم..."

# 1. Environment Detection: Native Termux vs Debian PRoot vs Standard Linux
IS_TERMUX=false
IS_PROOT_DEBIAN=false
ARCH=$(uname -m)

if [ -d "/data/data/com.termux" ] || [ -n "${TERMUX_VERSION:-}" ]; then
  IS_TERMUX=true
  ENV_NAME="Termux بومی اندروید"
elif [ -f "/etc/debian_version" ]; then
  IS_PROOT_DEBIAN=true
  ENV_NAME="دبیان (PRoot / Linux)"
else
  ENV_NAME="لینوکس استاندارد"
fi

echo -e "  - نوع محیط شناسایی‌شده: ${GREEN}${ENV_NAME}${NC}"
echo -e "  - معماری پردازنده: ${GREEN}${ARCH}${NC}"

# Check Architecture (ARM64 / AArch64 or x86_64)
if [[ "${ARCH}" != "aarch64" && "${ARCH}" != "arm64" && "${ARCH}" != "x86_64" ]]; then
  echo -e "${YELLOW}[!] هشدار: معماری ${ARCH} استاندارد تست‌شده نیست؛ ممکن است باینری‌ها نیاز به بیلد محلی داشته باشند.${NC}"
fi

# 2. Check Storage Space (at least 200MB free required)
FREE_KB=$(df -k "$HOME" | awk 'NR==2 {print $4}')
if [ -n "$FREE_KB" ] && [ "$FREE_KB" -lt 200000 ]; then
  echo -e "${RED}[خطا] فضای ذخیره‌سازی کافی نیست. حداقل ۲۰۰ مگابایت فضای خالی در مسیر خانه ($HOME) نیاز است.${NC}"
  exit 1
fi

# 3. Check and report missing packages
MISSING_PKGS=()

command -v git >/dev/null 2>&1 || MISSING_PKGS+=("git")
command -v python3 >/dev/null 2>&1 || MISSING_PKGS+=("python3")
command -v curl >/dev/null 2>&1 || MISSING_PKGS+=("curl")

if [ ${#MISSING_PKGS[@]} -gt 0 ]; then
  echo -e "${RED}[!] وابستگی‌های ضروری زیر بر روی سیستم نصب نیستند:${NC} ${MISSING_PKGS[*]}"
  echo -e "\nلطفاً دستور زیر را جهت نصب بسته‌ها اجرا کنید:"
  if [ "$IS_TERMUX" = true ]; then
    echo -e "${CYAN}pkg update && pkg install -y ${MISSING_PKGS[*]} python-pip${NC}"
  else
    echo -e "${CYAN}apt-get update && apt-get install -y ${MISSING_PKGS[*]} python3-pip python3-venv${NC}"
  fi
  exit 1
fi

# 4. Check python version (Python 3.10+ required)
PY_VER=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
PY_MAJOR=$(python3 -c 'import sys; print(sys.version_info[0])')
PY_MINOR=$(python3 -c 'import sys; print(sys.version_info[1])')

if [ "$PY_MAJOR" -lt 3 ] || ([ "$PY_MAJOR" -eq 3 ] && [ "$PY_MINOR" -lt 10 ]); then
  echo -e "${RED}[خطا] نسخه پایتون باید ۳.۱۰ یا بالاتر باشد. نسخه فعلی: ${PY_VER}${NC}"
  exit 1
fi

echo -e "  - مفسر پایتون: ${GREEN}Python ${PY_VER} (تأیید شد)${NC}"

# 5. Check sqlite3 support in python
if ! python3 -c 'import sqlite3' >/dev/null 2>&1; then
  echo -e "${RED}[خطا] ماژول پایتون sqlite3 موجود نیست. لطفاً پایتون کامل سیستم را نصب کنید.${NC}"
  exit 1
fi

# 6. Target installation directory
TARGET_DIR="${HOME}/work/XGPT-AUTOMOUSE"
mkdir -p "${HOME}/work"

echo -e "\n[*] دایرکتوری هدف نصب: ${CYAN}${TARGET_DIR}${NC}"

# If bootstrap is run inside repo, invoke installer directly
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PARENT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

if [ -f "${PARENT_DIR}/installer/install.sh" ]; then
  echo -e "[*] اجرای اسکریپت نصب داخلی..."
  exec "${PARENT_DIR}/installer/install.sh" "$@"
else
  # If bootstrap was curled remotely by user
  if [ ! -d "${TARGET_DIR}/.git" ]; then
    echo -e "[+] دریافت آخرین نسخه ریپازیتوری از GitHub..."
    git clone --depth 1 https://github.com/ilya024as/XLevel-Panel1.git "${TARGET_DIR}/repo_tmp"
    cp -rn "${TARGET_DIR}/repo_tmp/XGPT-AUTOMOUSE/." "${TARGET_DIR}/"
    rm -rf "${TARGET_DIR}/repo_tmp"
  fi
  exec "${TARGET_DIR}/installer/install.sh" "$@"
fi
