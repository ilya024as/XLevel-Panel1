# XGPT AUTOMOUSE — Phase 6.2 Device Diagnostics Report

**Date:** 2026-12-30  
**Inspection Tool:** `scripts/device_diagnostic.py`  
**Standardized Statuses:** `PASS`, `FAIL`, `BLOCKED`, `PARTIAL`, `NOT_TESTED`, `CONFIGURED`, `NOT_CONFIGURED`  

---

## 1. Automated Diagnostic Run Output

```text
==================================================================
  XGPT AUTOMOUSE — گزارش جامع سلامت و عیب‌یابی سامانه (Doctor)
==================================================================
در حال اجرای بازرسی عمیق و غیرمخرب بر بستر محیط اجرایی...

[     PASS     ] معماری و سیستم‌عامل (OS & Architecture)
                 └─ Linux (x86_64) [Linux Environment]
[     PASS     ] نسخه مفسر پایتون (Python Runtime >= 3.9)
                 └─ Python 3.11.2
[   PARTIAL    ] محیط ایزوله اجرایی (Virtual Environment)
                 └─ محیط مجازی محلی (.venv) یافت نشد (استفاده از پایتون سیستم)
[     PASS     ] یکپارچگی ساختار محصول (Project Structure)
                 └─ مسیر کامل /home/user/XLevel-Panel1/XGPT-AUTOMOUSE (کلیه دایرکتوری‌های حیاتی موجود است)
[     PASS     ] سلامت فایل پیکربندی (Configuration Integrity)
                 └─ ساختار JSON معتبر و فاقد کلید متن‌ساده
[     PASS     ] انبار ایزوله کلیدها (SecretStore Permissions)
                 └─ مجوز POSIX امن (0600) و ایزوله
[     PASS     ] پایگاه داده SQLite (Database & WAL Mode)
                 └─ دیتابیس در دسترس (حالت: WAL، گفتگوها: 0)
[     PASS     ] فضای کاری پروژه‌ها (Workspace Access)
                 └─ دایرکتوری فضای کاری دارای مجوزهای خواندن و نوشتن است
[     PASS     ] وضعیت دیمن و وب‌سرور (XGPT Server Status)
                 └─ سرور آنلاین و پاسخگوی اندپوینت /api/system/health است
[     PASS     ] زیرسیستم ترمینال PTY (Terminal Subsystem)
                 └─ پشتیبانی از PTY و نشست تعاملی Bash در پایتون فعال است
[  CONFIGURED  ] وضعیت پرووایدر FreeToken (Provider Status)
                 └─ متصل به آدرس http://127.0.0.1:3000
[     PASS     ] فضای ذخیره‌سازی و لاگ‌ها (Disk & Logs)
                 └─ 18746 مگابایت فضای خالی در دیسک موجود است
[  NOT_TESTED  ] سرویس Shizuku و شتاب‌سخت‌افزاری
                 └─ محیط لینوکس/Sandbox (روی گوشی فیزیکی با 'xgpt doctor' تست شود)

==================================================================
```
