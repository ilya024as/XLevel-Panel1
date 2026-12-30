#!/usr/bin/env python3
"""XGPT AUTOMOUSE · Physical Android & Device Diagnostics Package.

Safe standalone diagnostic tool designed to be executed directly on the user's
physical device (e.g. POCO X7 Pro running Android 14/15, Termux, Debian PRoot).

Audits:
- System Architecture & OS Environment (Android/Termux vs Linux)
- Shizuku Service Detection & Permission Status (without assuming root)
- ADB Connectivity (local / wireless debug)
- Termux / PRoot Debian API capabilities
- Local Network & XGPT Workstation Reachability
- Honest reporting: Never assumes granted permissions without functional verification.
"""
import json
import os
import platform
import shutil
import subprocess
import sys
import time
import urllib.request


def run_cmd(cmd: list[str], timeout: float = 5.0) -> tuple[int, str, str]:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout.strip(), p.stderr.strip()
    except FileNotFoundError:
        return 127, "", f"Binary '{cmd[0]}' not found"
    except subprocess.TimeoutExpired:
        return 124, "", f"Timeout after {timeout}s"


def diagnose_environment() -> dict:
    report = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
        "architecture": platform.machine(),
        "platform": sys.platform,
        "is_android": False,
        "is_termux": False,
        "shizuku_detected": False,
        "shizuku_uid": None,
        "adb_available": False,
        "adb_devices": [],
        "termux_api_available": False,
        "xgpt_server_reachable": False,
    }

    # 1. Check Android & Termux
    termux_prefix = os.environ.get("PREFIX", "")
    if "com.termux" in termux_prefix or os.path.exists("/data/data/com.termux"):
        report["is_termux"] = True
        report["is_android"] = True
    elif os.path.exists("/system/build.prop"):
        report["is_android"] = True

    # 2. Check Shizuku service via getprop (accessible via adb shell or local shell)
    rc, out, _ = run_cmd(["getprop", "service.shizuku"])
    if rc == 0 and out:
        report["shizuku_detected"] = True
        report["shizuku_service_prop"] = out

    # Check Shizuku binder ping if rish is available
    if shutil.which("rish"):
        rc_rish, out_rish, _ = run_cmd(["rish", "-c", "id -u"])
        if rc_rish == 0 and out_rish.isdigit():
            report["shizuku_detected"] = True
            report["shizuku_uid"] = int(out_rish)

    # 3. Check ADB
    if shutil.which("adb"):
        report["adb_available"] = True
        rc_adb, out_adb, _ = run_cmd(["adb", "devices"])
        if rc_adb == 0:
            lines = [l.strip() for l in out_adb.splitlines()[1:] if l.strip()]
            report["adb_devices"] = lines

    # 4. Check Termux API
    if shutil.which("termux-battery-status"):
        rc_bat, out_bat, _ = run_cmd(["termux-battery-status"])
        if rc_bat == 0:
            report["termux_api_available"] = True
            try:
                report["battery"] = json.loads(out_bat)
            except Exception:
                pass

    # 5. Check local XGPT server reachability (port 8080)
    for host in ["127.0.0.1", "localhost"]:
        try:
            req = urllib.request.Request(f"http://{host}:8080/api/system/health", headers={"User-Agent": "XGPT-Device-Diag"})
            with urllib.request.urlopen(req, timeout=3) as resp:
                if resp.status == 200:
                    report["xgpt_server_reachable"] = True
                    break
        except Exception:
            pass

    return report


def main():
    print("=" * 65)
    print("  XGPT AUTOMOUSE — Physical Device Diagnostics")
    print("=" * 65)
    print("Running non-destructive inspection...\n")

    report = diagnose_environment()

    print(f"[*] Architecture:        {report['architecture']}")
    print(f"[*] Android Environment: {'YES' if report['is_android'] else 'NO (Standard Linux / Cloud VM)'}")
    print(f"[*] Termux Detected:     {'YES' if report['is_termux'] else 'NO'}")
    print(f"[*] Shizuku Service:     {'DETECTED (UID: ' + str(report['shizuku_uid']) + ')' if report['shizuku_detected'] else 'NOT DETECTED'}")
    print(f"[*] ADB Binary:          {'AVAILABLE (' + str(len(report['adb_devices'])) + ' devices)' if report['adb_available'] else 'NOT INSTALLED'}")
    print(f"[*] Termux API:          {'FUNCTIONAL' if report['termux_api_available'] else 'NOT DETECTED'}")
    print(f"[*] XGPT Server (8080):  {'ONLINE' if report['xgpt_server_reachable'] else 'OFFLINE / UNREACHABLE'}")
    print("\n[+] Detailed Evidence Output:")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
