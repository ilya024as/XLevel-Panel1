"""XGPT AUTOMOUSE · Task planner.

Decomposes an understood intent into an explicit, inspectable plan of steps.
Each step declares the capability it needs and its risk level, so the
execution gateway can enforce approvals before anything runs.
"""
from __future__ import annotations

from ..intelligence.intent import IntentResult

# intent -> plan template. Steps: (title, capability_id, risk, description)
_PLANS: dict[str, list[tuple[str, str, str, str]]] = {
    "model_status": [
        ("بررسی پیکربندی گیت‌وی FreeToken", "freetoken.gateway", "read",
         "خواندن base_url و وضعیت پیکربندی"),
        ("تست اتصال به /api/v1/models", "freetoken.gateway", "read",
         "درخواست واقعی به گیت‌وی و بررسی فهرست مدل‌ها"),
        ("تست تولید متن با auto-smart", "freetoken.gateway", "low",
         "یک درخواست chat واقعی برای تأیید end-to-end"),
        ("گزارش علت ریشه‌ای و راه‌حل امن", "database.sqlite", "read",
         "جمع‌بندی شواهد و پیشنهاد امن‌ترین اصلاح"),
    ],
    "diagnose": [
        ("جمع‌آوری شواهد از رجیستری قابلیت‌ها", "database.sqlite", "read",
         "خواندن وضعیت فعلی همهٔ قابلیت‌ها"),
        ("بررسی سلامت اجزای مرتبط", "shell.execution", "read",
         "تست‌های سبک روی اجزای مشکوک"),
        ("تشکیل فرضیهٔ علت ریشه‌ای", "database.sqlite", "read",
         "مقایسهٔ رفتار مورد انتظار و واقعی"),
        ("پیشنهاد کوچک‌ترین اصلاح امن", "database.sqlite", "read",
         "با ذکر ریسک و نیاز به تأیید"),
    ],
    "code_task": [
        ("بررسی فضای کاری و ساختار پروژه", "workspace.read", "read",
         "فهرست فایل‌ها و وضعیت git"),
        ("بررسی در دسترس بودن موتور OpenCode", "opencode.engine", "read",
         "تست باینری و پیکربندی OpenCode"),
        ("اجرای وظیفهٔ برنامه‌نویسی", "opencode.engine", "medium",
         "واگذاری به OpenCode با context کامل"),
        ("اجرای تست‌ها و بررسی رگرسیون", "python.runtime", "low",
         "تست‌های پروژه و گزارش نتیجه"),
    ],
    "test_run": [
        ("شناسایی فریم‌ورک تست پروژه", "workspace.read", "read",
         "بررسی فایل‌های تست و پیکربندی"),
        ("اجرای تست‌ها", "python.runtime", "low",
         "اجرای واقعی تست‌ها و ثبت خروجی"),
        ("گزارش نتیجه و رگرسیون‌ها", "database.sqlite", "read",
         "خلاصهٔ فارسی نتیجه"),
    ],
    "file_inspect": [
        ("فهرست‌کردن فضای کاری", "workspace.read", "read",
         "ساختار درختی فایل‌ها"),
        ("خواندن فایل‌های مرتبط", "workspace.read", "read",
         "محتوای فایل‌های مورد نظر"),
        ("گزارش یافته‌ها", "database.sqlite", "read",
         "خلاصهٔ فارسی"),
    ],
    "terminal_command": [
        ("اعتبارسنجی دستور و سطح ریسک", "shell.execution", "read",
         "بررسی دستور در برابر سیاست امنیتی"),
        ("اجرای دستور در ترمینال مدیریت‌شده", "terminal.session", "medium",
         "اجرای واقعی با ثبت در audit"),
        ("گزارش خروجی", "database.sqlite", "read",
         "نمایش خروجی و خطاها"),
    ],
    "android_query": [
        ("تشخیص ADB و دستگاه‌های متصل", "adb.bridge", "read",
         "adb devices واقعی"),
        ("تشخیص سرویس Shizuku", "shizuku.service", "read",
         "getprop service.shizuku"),
        ("گزارش قابلیت‌های اندروید", "database.sqlite", "read",
         "چه چیزی ممکن است و چه چیزی نه"),
    ],
    "upgrade_advice": [
        ("تحلیل رجیستری قابلیت‌ها", "database.sqlite", "read",
         "یافتن گلوگاه‌ها و قابلیت‌های تأییدنشده"),
        ("اولویت‌بندی ارتقاها", "database.sqlite", "read",
         "بر اساس سود، ریسک و هزینه"),
        ("ارائهٔ پیشنهاد قدم بعدی", "database.sqlite", "read",
         "با شواهد و معیار موفقیت"),
    ],
}


def plan_for(intent: IntentResult, original_request: str) -> list[dict]:
    template = _PLANS.get(intent.intent, [])
    steps = []
    for i, (title, cap, risk, desc) in enumerate(template, start=1):
        steps.append({
            "n": i,
            "title": title,
            "capability": cap,
            "risk": risk,
            "description": desc,
            "status": "pending",
        })
    return steps


def summarize(plan: list[dict]) -> str:
    if not plan:
        return "برنامه‌ای لازم نیست."
    lines = ["برنامهٔ اجرایی:"]
    for s in plan:
        lines.append(f"{s['n']}. {s['title']}")
    return "\n".join(lines)
