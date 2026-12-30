# XGPT AUTOMOUSE — Mobile Runtime Status & Security Profile

**Date:** 2026-12-30  
**Target Architecture:** ARM64 (aarch64) Linux / Android Termux / PRoot Debian  
**Runtime Engine:** Python 3.10+ Stdlib Virtual Environment (`.venv`)  

---

## 1. Network & Process Isolation Profile

| Security Control | Configured Value | Verification Method |
| :--- | :--- | :--- |
| **Default Binding** | `127.0.0.1:8080` | Confirmed in `config/settings.json` and `main.py`. Localhost only. |
| **LAN Exposure** | Disabled by default (`allow_lan: false`) | Prevents terminal & tool exposure on shared Wi-Fi networks. |
| **Request Payload Cap** | `1,048,576 bytes` (1 MB) | Server rejects oversized JSON payloads with HTTP 413. |
| **Static File Boundary** | `apps/dashboard/` | Canonical path resolution (`Path.resolve()`) blocks path traversal. |
| **PID Management** | `runtime/xgpt.pid` | Process management script (`scripts/xgpt`) cleans stale PIDs gracefully. |
| **Log Rotation** | `runtime/xgpt.log` | Appends stdout/stderr; viewable via `xgpt logs`. |

---

## 2. Capability Status on Non-Rooted Android Device

- **Shell Execution:** Supported within Termux / PRoot Debian userspace.
- **Workspace Read/Write:** Fully supported in `$HOME/work/XGPT-AUTOMOUSE/workspace`.
- **Database (SQLite):** Supported with WAL mode.
- **OpenCode:** Optional; runs if Node.js & `opencode-ai` are installed via npm.
- **FreeToken:** Supported via local instance or configured remote endpoint.
- **Shizuku:** Read-only detection of service status via `getprop service.shizuku` and `rish`. Never assumed to be root.
- **Root Operations:** Blocked / Unsupported on non-rooted devices.
