#!/usr/bin/env bash
# XGPT AUTOMOUSE · Safe, Repeatable Installer & Upgrade Script
#
# Idempotent: Can be re-run safely without overwriting existing data or configuration.
# Preserves: SQLite database, settings.json, custom workspace files.
set -e

BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
echo "=================================================================="
echo "  XGPT AUTOMOUSE — Installation & Verification Script"
echo "=================================================================="
echo "[*] Project Directory: ${BASE_DIR}"

# 1. Dependency checks
echo "[+] Checking runtime dependencies..."
command -v python3 >/dev/null 2>&1 || { echo "[!] Error: python3 is required"; exit 1; }
command -v node >/dev/null 2>&1 || { echo "[!] Warning: node is recommended for OpenCode"; }
command -v npm >/dev/null 2>&1 || { echo "[!] Warning: npm is recommended for OpenCode"; }

PY_VER=$(python3 -c "import sys; print('.'.join(map(str, sys.version_info[:2])))")
echo "  - Python version: ${PY_VER}"

# 2. Directory structure creation
echo "[+] Ensuring required workspace directories..."
mkdir -p "${BASE_DIR}/workspace"
mkdir -p "${BASE_DIR}/backups"
mkdir -p "${BASE_DIR}/database"
mkdir -p "${BASE_DIR}/docs/verification"

# 3. Configuration check (never overwrite existing settings)
if [ ! -f "${BASE_DIR}/config/settings.json" ]; then
  echo "[+] Creating default configuration in config/settings.json..."
  cat <<'EOF' > "${BASE_DIR}/config/settings.json"
{
  "server": { "host": "0.0.0.0", "port": 8080 },
  "workspace_root": "./workspace",
  "database": { "path": "./database/xgpt.db" },
  "freetoken": {
    "base_url": "",
    "api_key": "",
    "preferred_model": "auto-smart",
    "fast_model": "auto-fast"
  },
  "opencode": { "binary": "opencode", "timeout_seconds": 300 },
  "security": {
    "approval_policy": {
      "read": "auto",
      "low": "auto",
      "medium": "require_approval",
      "high": "require_approval",
      "critical": "manual_confirm_required"
    }
  }
}
EOF
else
  echo "[*] Existing config/settings.json found — preserving user configuration."
fi

# 4. Run automated test suite
echo "[+] Running verification test suite..."
python3 -m unittest discover -s "${BASE_DIR}/tests" -p "test_*.py"

echo "=================================================================="
echo "  [✓] XGPT AUTOMOUSE is installed, verified, and ready to start."
echo "      Run: cd ${BASE_DIR} && python3 main.py"
echo "=================================================================="
