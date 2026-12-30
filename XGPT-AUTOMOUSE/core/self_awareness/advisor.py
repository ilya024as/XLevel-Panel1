"""XGPT AUTOMOUSE · Intelligent Upgrade Advisor.

Continuously evaluates current environment evidence to recommend high-impact,
evidence-driven upgrades. Never recommends generic fluff.
"""
from __future__ import annotations

from typing import Any, List, Dict


class UpgradeAdvisor:
    def __init__(self, registry: Any):
        self.registry = registry

    def generate_recommendations(self) -> List[Dict[str, Any]]:
        recs = []
        caps = {c["id"]: c for c in self.registry.all()}

        # Check OpenCode
        opencode = caps.get("opencode.engine")
        if opencode and opencode["state"] in ("DEPENDENCY_MISSING", "FAILED"):
            recs.append({
                "title": "نصب و راه‌اندازی موتور مهندسی OpenCode",
                "problem": "موتور تخصصی کدنویسی OpenCode نصب نیست، بنابراین اجرای وظایف برنامه‌نویسی با محدودیت مواجه است.",
                "evidence": opencode.get("test_result", {}).get("detail", "باینری یافت نشد"),
                "proposed_upgrade": "نصب پکیج npm جهانی opencode-ai و تنظیم مدل پیش‌فرض",
                "expected_improvement": "امکان اجرای کدنویسی مستقیم، بررسی پول ریکوئست و ویرایش پروژه‌ها",
                "risk": "medium",
                "requires_approval": True,
                "command": "npm install -g opencode-ai"
            })

        # Check FreeToken
        freetoken = caps.get("freetoken.gateway")
        if freetoken and freetoken["state"] in ("NOT_CONFIGURED", "FAILED"):
            recs.append({
                "title": "اتصال گیت‌وی مدل FreeToken (Auto Smart)",
                "problem": "گیت‌وی مدل FreeToken هنوز به یک آدرس معتبر متصل نشده است.",
                "evidence": freetoken.get("test_result", {}).get("detail", "آدرس پایه خالی است"),
                "proposed_upgrade": "راه‌اندازی سرور محلی یا وارد کردن URL نمونه معتبر FreeToken در config/settings.json",
                "expected_improvement": "استفاده از مدل هوشمند auto-smart با تولید پاسخ و حل مسأله به‌صورت خودکار",
                "risk": "low",
                "requires_approval": False,
                "command": "تنظیم آدرس در config/settings.json"
            })

        # Check Android / ADB
        adb = caps.get("adb.bridge")
        if adb and adb["state"] in ("DEPENDENCY_MISSING", "AVAILABLE_WITH_LIMITATIONS"):
            recs.append({
                "title": "فعال‌سازی اتصال ADB و شناسایی دستگاه اندروید",
                "problem": "دستگاه اندرویدی متصل/مجاز برای عملیات ADB شناسایی نشده است.",
                "evidence": adb.get("test_result", {}).get("detail", ""),
                "proposed_upgrade": "اتصال کابل، فعال‌سازی USB Debugging و تأیید اثر انگشت RSA کلید کامپیوتر روی گوشی",
                "expected_improvement": "مشاهده وضعیت دستگاه، استخراج لاگ‌ها و مدیریت برنامه‌ها در محیط اندروید",
                "risk": "low",
                "requires_approval": False,
                "command": "adb devices"
            })

        return recs
