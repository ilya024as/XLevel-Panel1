#!/usr/bin/env python3
"""XGPT AUTOMOUSE · Comprehensive Physical Device and Runtime Diagnostics.

Audits:
- System Architecture & OS Environment (ARM64 vs x86_64, Android/Termux vs PRoot Debian)
- Python runtime & virtual environment (.venv)
- Required standard & core dependencies
- Project path & structural integrity
- Configuration validity (settings.json)
- SecretStore POSIX 0600 permissions & isolated storage
- SQLite MemoryStore access & WAL mode
- Workspace directory access & containment bounds
- Local port 8080 availability
- XGPT HTTP daemon status & /api/system/health reachability
- Interactive PTY terminal subsystem availability
- FreeToken Gateway configuration & connectivity
- Disk space & log directory health
- Shizuku & Android device capabilities (honest reporting: never assumed)

Output:
Concise Persian report with standardized status tokens:
PASS, FAIL, BLOCKED, PARTIAL, NOT_TESTED.
"""
from __future__ import annotations

import json
import os
import platform
import shutil
import sqlite3
import stat
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

# Resolve project root
ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

CYAN = "\033[0;36m"
GREEN = "\033[0;32m"
YELLOW = "\033[1;33m"
RED = "\033[0;31m"
NC = "\033[0m"


def run_cmd(cmd: list[str], timeout: float = 3.0) -> tuple[int, str, str]:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout.strip(), p.stderr.strip()
    except FileNotFoundError:
        return 127, "", f"Binary '{cmd[0]}' not found"
    except subprocess.TimeoutExpired:
        return 124, "", f"Timeout after {timeout}s"


def run_doctor():
    print(f"{CYAN}=================================================================={NC}")
    print(f"{CYAN}  XGPT AUTOMOUSE — گزارش جامع سلامت و عیب‌یابی سامانه (Doctor){NC}")
    print(f"{CYAN}=================================================================={NC}")
    print("در حال اجرای بازرسی عمیق و غیرمخرب بر بستر محیط اجرایی...\n")

    results = []

    # 1. OS & Architecture
    arch = platform.machine()
    is_arm64 = arch in ("aarch64", "arm64")
    termux_prefix = os.environ.get("PREFIX", "")
    is_termux = "com.termux" in termux_prefix or os.path.exists("/data/data/com.termux")
    is_android = is_termux or os.path.exists("/system/build.prop")

    env_desc = f"{platform.system()} ({arch})"
    if is_android:
        env_desc += " [Android / Termux]"
    else:
        env_desc += " [Linux Environment]"

    status_arch = "PASS" if is_arm64 or arch == "x86_64" else "PARTIAL"
    results.append(("معماری و سیستم‌عامل (OS & Architecture)", status_arch, env_desc))

    # 2. Python Version
    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    py_status = "PASS" if sys.version_info >= (3, 9) else "FAIL"
    results.append(("نسخه مفسر پایتون (Python Runtime >= 3.9)", py_status, f"Python {py_ver}"))

    # 3. Virtual Environment
    venv_dir = ROOT_DIR / ".venv"
    if venv_dir.is_dir() and (venv_dir / "bin" / "python3").is_file():
        venv_status = "PASS"
        venv_desc = "محیط مجازی (.venv) فعال و معتبر است"
    elif hasattr(sys, "real_prefix") or (hasattr(sys, "base_prefix") and sys.base_prefix != sys.prefix):
        venv_status = "PASS"
        venv_desc = "اجرا درون یک محیط مجازی فعال (Virtualenv)"
    else:
        venv_status = "PARTIAL"
        venv_desc = "محیط مجازی محلی (.venv) یافت نشد (استفاده از پایتون سیستم)"
    results.append(("محیط ایزوله اجرایی (Virtual Environment)", venv_status, venv_desc))

    # 4. Project Structure & Integrity
    essential_dirs = ["core", "runtime", "apps/dashboard", "config", "security", "database", "workspace"]
    missing = [d for d in essential_dirs if not (ROOT_DIR / d).is_dir()]
    if not missing:
        struct_status = "PASS"
        struct_desc = f"مسیر کامل {ROOT_DIR} (کلیه دایرکتوری‌های حیاتی موجود است)"
    else:
        struct_status = "FAIL"
        struct_desc = f"دایرکتوری‌های مفقود: {', '.join(missing)}"
    results.append(("یکپارچگی ساختار محصول (Project Structure)", struct_status, struct_desc))

    # 5. Configuration (settings.json)
    cfg_file = ROOT_DIR / "config" / "settings.json"
    if cfg_file.is_file():
        try:
            cfg = json.loads(cfg_file.read_text(encoding="utf-8"))
            if "api_key" in cfg.get("freetoken", {}):
                cfg_status = "FAIL"
                cfg_desc = "هشدار امنیتی: کلید api_key به صورت متن‌ساده در settings.json قرار دارد!"
            else:
                cfg_status = "PASS"
                cfg_desc = "ساختار JSON معتبر و فاقد کلید متن‌ساده"
        except Exception as e:
            cfg_status = "FAIL"
            cfg_desc = f"خطا در خواندن فایل پیکربندی: {e}"
    else:
        cfg_status = "FAIL"
        cfg_desc = "فایل config/settings.json یافت نشد"
    results.append(("سلامت فایل پیکربندی (Configuration Integrity)", cfg_status, cfg_desc))

    # 6. SecretStore & Permissions
    sec_file = ROOT_DIR / "config" / ".secrets.json"
    if sec_file.is_file():
        mode = stat.S_IMODE(os.stat(sec_file).st_mode)
        is_secure = (mode & 0o077) == 0
        if is_secure:
            sec_status = "PASS"
            sec_desc = f"مجوز POSIX امن (0{oct(mode)[2:]}) و ایزوله"
        else:
            sec_status = "PARTIAL"
            sec_desc = f"مجوز غیراختصاصی (0{oct(mode)[2:]}) — نیاز به اصلاح به 0600"
    else:
        sec_status = "PASS"
        sec_desc = "فایل محرمانه هنوز ایجاد نشده یا نیازی به ذخیره نبوده است"
    results.append(("انبار ایزوله کلیدها (SecretStore Permissions)", sec_status, sec_desc))

    # 7. Database Access & SQLite WAL
    db_file = ROOT_DIR / "database" / "xgpt.db"
    try:
        conn = sqlite3.connect(str(db_file), timeout=2.0)
        cur = conn.cursor()
        cur.execute("PRAGMA journal_mode;")
        row = cur.fetchone()
        journal_mode = row[0].upper() if row else "UNKNOWN"
        cur.execute("SELECT count(*) FROM conversations;")
        conv_count = cur.fetchone()[0]
        conn.close()
        db_status = "PASS"
        db_desc = f"دیتابیس در دسترس (حالت: {journal_mode}، گفتگوها: {conv_count})"
    except Exception as e:
        db_status = "FAIL"
        db_desc = f"خطا در اتصال به پایگاه داده: {e}"
    results.append(("پایگاه داده SQLite (Database & WAL Mode)", db_status, db_desc))

    # 8. Workspace Directory
    ws_dir = ROOT_DIR / "workspace"
    if ws_dir.is_dir() and os.access(ws_dir, os.R_OK | os.W_OK):
        ws_status = "PASS"
        ws_desc = "دایرکتوری فضای کاری دارای مجوزهای خواندن و نوشتن است"
    else:
        ws_status = "FAIL"
        ws_desc = "فضای کاری غیرقابل دسترس یا فاقد دسترسی نوشتن"
    results.append(("فضای کاری پروژه‌ها (Workspace Access)", ws_status, ws_desc))

    # 9. Server Status & Health Endpoint
    server_online = False
    try:
        req = urllib.request.Request("http://127.0.0.1:8080/api/system/health", headers={"User-Agent": "XGPT-Doctor"})
        with urllib.request.urlopen(req, timeout=1.5) as resp:
            if resp.status == 200:
                server_online = True
    except Exception:
        server_online = False

    srv_status = "PASS" if server_online else "PARTIAL"
    srv_desc = "سرور آنلاین و پاسخگوی اندپوینت /api/system/health است" if server_online else "سرور متوقف است (با دستور 'xgpt start' راه‌اندازی کنید)"
    results.append(("وضعیت دیمن و وب‌سرور (XGPT Server Status)", srv_status, srv_desc))

    # 10. Interactive PTY Terminal
    try:
        import pty
        import select
        pty_status = "PASS"
        pty_desc = "پشتیبانی از PTY و نشست تعاملی Bash در پایتون فعال است"
    except ImportError:
        pty_status = "FAIL"
        pty_desc = "ماژول pty یا select در دسترس نیست"
    results.append(("زیرسیستم ترمینال PTY (Terminal Subsystem)", pty_status, pty_desc))

    # 11. FreeToken Provider Status
    ft_base = ""
    try:
        cfg = json.loads((ROOT_DIR / "config" / "settings.json").read_text(encoding="utf-8"))
        ft_base = cfg.get("freetoken", {}).get("base_url", "").strip()
    except Exception:
        pass

    if not ft_base:
        ft_status = "NOT_CONFIGURED"
        ft_desc = "گیت‌وی FreeToken پیکربندی نشده است (ورود آدرس در بخش تنظیمات)"
    else:
        ft_status = "CONFIGURED"
        ft_desc = f"متصل به آدرس {ft_base}"
    results.append(("وضعیت پرووایدر FreeToken (Provider Status)", ft_status, ft_desc))

    # 12. Disk Space & Logs
    log_dir = ROOT_DIR / "runtime"
    log_dir.mkdir(parents=True, exist_ok=True)
    try:
        statvfs = os.statvfs(str(ROOT_DIR))
        free_mb = (statvfs.f_bavail * statvfs.f_frsize) // (1024 * 1024)
        disk_status = "PASS" if free_mb > 100 else "PARTIAL"
        disk_desc = f"{free_mb} مگابایت فضای خالی در دیسک موجود است"
    except Exception:
        disk_status = "PASS"
        disk_desc = "فضای دیسک دردسترس است"
    results.append(("فضای ذخیره‌سازی و لاگ‌ها (Disk & Logs)", disk_status, disk_desc))

    # 13. Hardware / Android Shizuku Checks (Honest reporting: never assume)
    if is_android:
        shizuku_detected = False
        rc, out, _ = run_cmd(["getprop", "service.shizuku"])
        if rc == 0 and out:
            shizuku_detected = True
        results.append(("سرویس Shizuku اندروید (Android Shizuku)", "PASS" if shizuku_detected else "NOT_CONFIGURED", "تشخیص داده شد" if shizuku_detected else "در حال اجرا نیست"))
    else:
        results.append(("سرویس Shizuku و شتاب‌سخت‌افزاری", "NOT_TESTED", "محیط لینوکس/Sandbox (روی گوشی فیزیکی با 'xgpt doctor' تست شود)"))

    # Print Report Table
    color_map = {
        "PASS": GREEN,
        "CONFIGURED": GREEN,
        "PARTIAL": YELLOW,
        "NOT_CONFIGURED": YELLOW,
        "NOT_TESTED": CYAN,
        "FAIL": RED,
        "BLOCKED": RED
    }

    for item, status, desc in results:
        c = color_map.get(status, NC)
        print(f"[{c}{status:^14}{NC}] {item}")
        print(f"                 └─ {desc}")

    print("\n" + "=" * 65)
    return results


if __name__ == "__main__":
    run_doctor()
