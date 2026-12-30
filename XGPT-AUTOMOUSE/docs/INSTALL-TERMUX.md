# راهنمای جامع نصب و اجرای XGPT AUTOMOUSE در محیط Termux و Debian ARM64

> **Target Platform:** POCO X7 Pro · Android 14/15 · Termux / PRoot Debian ARM64 · Non-Rooted  
> **Target Installation Path:** `~/work/XGPT-AUTOMOUSE`  
> **Dashboard URL:** `http://127.0.0.1:8080`

---

## ⚡ ۱. دستور یک‌خطی نصب سریع (One-Command Quick Install)

کافیست در ترمینال Termux (یا محیط PRoot دبیان گوشی) دستور زیر را وارد کنید:

```bash
mkdir -p ~/work && cd ~/work && \
git clone https://github.com/ilya024as/XLevel-Panel1.git repo_tmp && \
cp -r repo_tmp/XGPT-AUTOMOUSE . && \
rm -rf repo_tmp && \
cd ~/work/XGPT-AUTOMOUSE && \
./installer/bootstrap-termux.sh
```

این دستور به صورت کاملاً خودکار:
1. نوع محیط (Termux بومی یا PRoot Debian)، حافظه خالی و معماری ARM64 را تشخیص می‌دهد.
2. پکیج‌های ضروری `python3` و `git` و `curl` را ارزیابی و اعلام می‌کند.
3. محیط ایزوله پایتون (`.venv`) اختصاصی برنامه را بدون آلودگی پایتون سراسری می‌سازد.
4. دایرکتوری‌های `database/`, `workspace/`, `backups/` را آماده می‌کند.
5. پیوند اجرایی دستور `xgpt` را در `~/.local/bin` یا مسیر PATH شما ایجاد می‌نماید.

---

## 🚀 ۲. راه‌اندازی و مدیریت روزمره با دستور `xgpt`

پس از اتمام نصب، برای مدیریت سیستم از دستورات استاندارد زیر استفاده کنید:

```bash
# ۱. اجرای سرور خودران در پس‌زمینه
xgpt start

# ۲. مشاهده وضعیت سرور و شناسه پروسه (PID)
xgpt status

# ۳. بررسی سلامت اندپوینت‌ها و قابلیت‌ها
xgpt health

# ۴. اجرای ابزار عیب‌یابی جامع دستگاه و اندروید
xgpt doctor

# ۵. مشاهده لاگ‌های جاری برنامه
xgpt logs

# ۶. توقف تمیز سرور
xgpt stop

# ۷. راه‌اندازی مجدد
xgpt restart
```

پس از اجرای `xgpt start`، مرورگر گوشی خود را باز کرده و به آدرس زیر بروید:
👉 **`http://127.0.0.1:8080`**

---

## 🛡️ ۳. وضعیت امنیت و اتصال شبکه موبایل

- **محدوده امن محلی (Localhost Only):** سرور به طور پیش‌فرض روی `127.0.0.1:8080` اجرا می‌شود تا اجرای دستورات ترمینال یا ابزارها به شبکه وای‌فای عمومی لوکال یا شبکه تلفن همراه اکسپوز نشود.
- **بدون نیاز به روت (Non-Rooted):** سیستم بدون هیچ دستکاری در پارتیشن‌های سیستمی اندروید در فضای کاربری مجاز (`$HOME/work/XGPT-AUTOMOUSE`) به صورت ایزوله فعالیت می‌کند.

---

## 📦 ۴. ابزارهای اختیاری و مکمل

### موتور کدنویسی OpenCode
در صورتی که مایلید OpenCode فعال شود:
```bash
pkg install nodejs-lts    # در ترموکس
# یا apt install nodejs npm # در دبیان
npm install -g opencode-ai
```
سپس دستور `xgpt doctor` را اجرا کنید تا وضعیت تشخیص داده شود.

### گیت‌وی مدل‌های رایگان FreeToken
برای اتصال به یک سرور محلی یا ریموت FreeToken، فایل تنظیمات `config/settings.json` را باز کرده و فیلد `base_url` را مقداردهی کنید:
```json
"freetoken": {
  "base_url": "http://127.0.0.1:3000",
  "preferred_model": "auto-smart"
}
```
تا زمانی که آدرس وارد نشود، سیستم با صداقت کامل وضعیت FreeToken را `NOT_CONFIGURED` اعلام می‌کند.

---

## 🔄 ۵. پشتیبان‌گیری، بازگردانی و ارتقای بدون تخریب

```bash
# تهیه نسخه پشتیبان کامل از دیتابیس و فضای کاری:
xgpt backup

# بازگردانی از آخرین نسخه پشتیبان:
xgpt restore ~/work/XGPT-AUTOMOUSE/backups/xgpt_backup_YYYYMMDD-HHMMSS.tar.gz

# ارتقای ایمن کدهای برنامه با حفظ تمام دیتابیس و تنظیمات:
xgpt upgrade
```
