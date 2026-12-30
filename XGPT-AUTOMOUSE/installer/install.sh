#!/usr/bin/env bash
# XGPT AUTOMOUSE · Safe, Repeatable Production Installer
# Target: $HOME/work/XGPT-AUTOMOUSE (or current directory if already in product root)
#
# Safety Principles:
# - Idempotent & Non-destructive: Never overwrites settings.json, databases, or backups.
# - Virtual Environment Isolation: Installs isolated .venv in project root.
# - Clear Persian feedback.

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

echo -e "${CYAN}==================================================================${NC}"
echo -e "${CYAN}  XGPT AUTOMOUSE — اسکریپت نصب و راه‌اندازی محصول${NC}"
echo -e "${CYAN}==================================================================${NC}"

# 1. Determine installation directory
INSTALL_DIR="${HOME}/work/XGPT-AUTOMOUSE"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CURRENT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

if [ "$CURRENT_ROOT" = "$INSTALL_DIR" ]; then
  DEST="$INSTALL_DIR"
else
  # If running from inside cloned repo or elsewhere
  DEST="${1:-$INSTALL_DIR}"
fi

echo -e "[*] مسیر نصب و استقرار: ${CYAN}${DEST}${NC}"
mkdir -p "${DEST}"

# 2. If target directory already exists with user data, preserve everything
if [ "$CURRENT_ROOT" != "$DEST" ]; then
  echo -e "[+] همگام‌سازی و استقرار فایل‌های محصول..."
  # Copy application files without clobbering user database or settings if they exist
  mkdir -p "${DEST}/apps" "${DEST}/core" "${DEST}/config" "${DEST}/engines" "${DEST}/orchestration" "${DEST}/runtime" "${DEST}/scripts" "${DEST}/tests" "${DEST}/docs" "${DEST}/installer" "${DEST}/workspace" "${DEST}/backups" "${DEST}/database"
  
  for dir in apps core orchestration runtime scripts security tests docs installer; do
    mkdir -p "${DEST}/${dir}"
    cp -r "${CURRENT_ROOT}/${dir}/"* "${DEST}/${dir}/" 2>/dev/null || true
  done

  # Copy engines safely excluding git/upstream
  mkdir -p "${DEST}/engines/freetoken" "${DEST}/engines/opencode"
  cp -r "${CURRENT_ROOT}/engines/freetoken/"*.py "${DEST}/engines/freetoken/" 2>/dev/null || true
  cp -r "${CURRENT_ROOT}/engines/opencode/"*.py "${DEST}/engines/opencode/" 2>/dev/null || true
  cp "${CURRENT_ROOT}/main.py" "${DEST}/main.py"
  cp "${CURRENT_ROOT}/README.md" "${DEST}/README.md"
  cp "${CURRENT_ROOT}/database/schema.sql" "${DEST}/database/schema.sql"

  # Preserve settings.json if already present
  if [ ! -f "${DEST}/config/settings.json" ] && [ -f "${CURRENT_ROOT}/config/settings.json" ]; then
    cp "${CURRENT_ROOT}/config/settings.json" "${DEST}/config/settings.json"
    echo -e "  - فایل تنظیمات پیش‌فرض ایجاد شد."
  else
    echo -e "  - ${GREEN}فایل تنظیمات قبلی شناسایی و حفظ گردید.${NC}"
  fi
fi

# 3. Dedicated Python Virtual Environment in .venv
echo -e "\n[*] در حال راه‌اندازی محیط ایزوله پایتون (Virtual Environment)..."
VENV_DIR="${DEST}/.venv"

if [ ! -d "${VENV_DIR}" ]; then
  python3 -m venv "${VENV_DIR}" || {
    echo -e "${YELLOW}[!] هشدار: venv ماژول مستقیم پایتون ناموفق بود؛ تلاش با python3 -m venv بدون pip...${NC}"
    python3 -m venv --without-pip "${VENV_DIR}"
  }
  echo -e "  - ${GREEN}محیط مجازی پایتون با موفقیت ساخته شد.${NC}"
else
  echo -e "  - ${GREEN}محیط مجازی پایتون از قبل موجود است.${NC}"
fi

# 4. Ensure scripts are executable
chmod +x "${DEST}/scripts/device_diagnostic.py" || true
chmod +x "${DEST}/installer/"*.sh || true

# 5. Create global symlink or launcher for `xgpt` command
LAUNCHER_SRC="${DEST}/scripts/xgpt"
if [ -f "${LAUNCHER_SRC}" ]; then
  chmod +x "${LAUNCHER_SRC}"
  # Offer symlink in ~/bin or ~/.local/bin if present in PATH
  for BIN_DIR in "${HOME}/.local/bin" "${HOME}/bin" "/data/data/com.termux/files/usr/bin" "/usr/local/bin"; do
    if [ -d "${BIN_DIR}" ] && [ -w "${BIN_DIR}" ]; then
      ln -sf "${LAUNCHER_SRC}" "${BIN_DIR}/xgpt"
      echo -e "  - ${GREEN}دستور 'xgpt' در مسیر ${BIN_DIR}/xgpt پیوند داده شد.${NC}"
      break
    fi
  done
fi

# 6. Check optional engines (OpenCode and FreeToken)
echo -e "\n[*] وضعیت یکپارچه‌سازی ابزارهای خارجی:"
if command -v opencode >/dev/null 2>&1; then
  OC_VER=$(opencode --version 2>/dev/null || echo "نامشخص")
  echo -e "  - موتور OpenCode: ${GREEN}نصب است (نسخه ${OC_VER})${NC}"
else
  echo -e "  - موتور OpenCode: ${YELLOW}نصب نیست (اختیاری — نصب: npm i -g opencode-ai)${NC}"
fi

FT_URL=$(python3 -c "import json; cfg=json.load(open('${DEST}/config/settings.json')); print(cfg.get('freetoken',{}).get('base_url',''))" 2>/dev/null || echo "")
if [ -n "$FT_URL" ]; then
  echo -e "  - گیت‌وی FreeToken: ${GREEN}پیکربندی‌شده روی ${FT_URL}${NC}"
else
  echo -e "  - گیت‌وی FreeToken: ${YELLOW}پیکربندی‌نشده (NOT_CONFIGURED — جهت اتصال در config/settings.json آدرس را وارد کنید)${NC}"
fi

# 7. Run self-test suite (skip when SKIP_TESTS is set)
if [ -z "${SKIP_TESTS:-}" ]; then
  echo -e "\n[*] در حال اجرای آزمون‌های سلامت و یکپارچگی محصول..."
  (cd "${DEST}" && "${VENV_DIR}/bin/python3" -m unittest discover -s tests -p "test_core.py") || (cd "${DEST}" && python3 -m unittest discover -s tests -p "test_core.py")
fi

echo -e "\n${GREEN}==================================================================${NC}"
echo -e "${GREEN}  [✓] نصب و تأیید سلامت XGPT AUTOMOUSE با موفقیت پایان یافت!${NC}"
echo -e "  مسیر استقرار: ${CYAN}${DEST}${NC}"
echo -e "  دستور شروع:   ${CYAN}cd ${DEST} && ./scripts/xgpt start${NC} یا ${CYAN}xgpt start${NC}"
echo -e "  آدرس داشبورد: ${CYAN}http://127.0.0.1:8080${NC}"
echo -e "${GREEN}==================================================================${NC}"
