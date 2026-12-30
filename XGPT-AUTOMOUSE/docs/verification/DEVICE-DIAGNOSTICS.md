# XGPT AUTOMOUSE — Physical Android & Device Diagnostics Guide

**Date:** 2026-12-30  
**Tool:** `scripts/device_diagnostic.py`  
**Target Hardware:** Physical POCO X7 Pro / Android Smartphone running Termux / PRoot Debian  

---

## 1. Purpose & Non-Destructive Operation

Because cloud sandbox environments do not have physical USB or binder connections to Android hardware, physical device capabilities (`shizuku.service`, `adb.bridge`, `android.accessibility`) must be verified on the actual device.

The `device_diagnostic.py` script:
- Is strictly read-only and safe.
- Does not request root permissions or assume Shizuku confers root.
- Reports real Android build properties, Shizuku binder status, and Termux APIs.

---

## 2. On-Device Execution Instructions

On the Android device (inside Termux or PRoot Debian):

```bash
# Clone or transfer the XGPT repository
cd XGPT-AUTOMOUSE

# Run the device diagnostics
python3 scripts/device_diagnostic.py
```

### Expected Output Fields:
- `is_android`: `true` when running on Android.
- `shizuku_detected`: `true` when Shizuku service is running.
- `shizuku_uid`: Detected execution UID (e.g., `2000` for shell / ADB, `0` for root).
- `adb_available`: `true` if local ADB client is available and authorized.
- `termux_api_available`: `true` if Termux:API is functional.
- `xgpt_server_reachable`: `true` if local XGPT server (port 8080) is accessible.
