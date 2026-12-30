"""XGPT AUTOMOUSE · Evidence-based capability reporting.

Generates the honest answer to "what can you do?" purely from the live
registry, plus the intelligent capability greeting shown when the system
changed since the user's last visit.
"""
from __future__ import annotations

from .registry import CapabilityRegistry

_STATE_FA = {
    "AVAILABLE": "در دسترس و تست‌شده",
    "AVAILABLE_WITH_LIMITATIONS": "در دسترس با محدودیت",
    "PERMISSION_REQUIRED": "نیازمند اجازهٔ کاربر",
    "DEPENDENCY_MISSING": "وابستگی نصب نیست",
    "NOT_CONFIGURED": "پیکربندی نشده",
    "FAILED": "تست ناموفق بود",
    "NOT_TESTED": "هنوز تست نشده",
    "UNSUPPORTED": "در این محیط پشتیبانی نمی‌شود",
    "UNKNOWN": "وضعیت نامشخص",
    "NOT_INSTALLED": "نصب نشده است",
    "UNAVAILABLE": "غیرقابل دسترس",
    "FUNCTIONALLY_TESTED": "آزمون عملکردی موفق",
    "END_TO_END_VERIFIED": "تأییدشده به‌صورت سرتاسری (E2E)",
}

_STATE_ICON = {
    "AVAILABLE": "✅",
    "AVAILABLE_WITH_LIMITATIONS": "⚠️",
    "PERMISSION_REQUIRED": "🔐",
    "DEPENDENCY_MISSING": "📦",
    "NOT_CONFIGURED": "⚙️",
    "FAILED": "❌",
    "NOT_TESTED": "❓",
    "UNSUPPORTED": "🚫",
    "UNKNOWN": "❓",
    "NOT_INSTALLED": "📦",
    "UNAVAILABLE": "⭕",
    "FUNCTIONALLY_TESTED": "🔬",
    "END_TO_END_VERIFIED": "💎",
}


def _fmt_cap(c: dict) -> str:
    icon = _STATE_ICON.get(c["state"], "❓")
    line = f"{icon} **{c['name']}** — {_STATE_FA.get(c['state'], c['state'])}"
    if c.get("last_verified_at"):
        line += f" (آخرین تست: {c['last_verified_at'][:16].replace('T', ' ')})"
    detail = (c.get("test_result") or {}).get("detail", "")
    if detail:
        line += f"\n   {detail}"
    if c.get("limitations"):
        line += f"\n   محدودیت: {c['limitations']}"
    return line


def capability_report(registry: CapabilityRegistry) -> str:
    """Full honest self-description, grouped by state, from live evidence."""
    caps = registry.all()
    groups: dict[str, list[dict]] = {}
    for c in caps:
        groups.setdefault(c["state"], []).append(c)

    out = ["گزارش قابلیت‌های من — بر اساس تست‌های واقعی روی همین سیستم:\n"]

    def section(title: str, state: str):
        items = groups.get(state, [])
        if not items:
            return
        out.append(f"**{title}**")
        for c in items:
            out.append(_fmt_cap(c))
        out.append("")

    section("✅ الان کار می‌کنند", "AVAILABLE")
    section("⚠️ کار می‌کنند ولی محدودیت دارند", "AVAILABLE_WITH_LIMITATIONS")
    section("🔐 نیازمند اجازهٔ شما هستند", "PERMISSION_REQUIRED")
    section("📦 نصب/پیکربندی نشده‌اند", "DEPENDENCY_MISSING")
    section("⚙️ پیکربندی نشده‌اند", "NOT_CONFIGURED")
    section("❌ تست آن‌ها ناموفق بوده", "FAILED")
    section("❓ هنوز تست نشده‌اند", "NOT_TESTED")
    section("🚫 در این محیط پشتیبانی نمی‌شوند", "UNSUPPORTED")

    avail = len(groups.get("AVAILABLE", []))
    total = len(caps)
    out.append(
        f"جمع‌بندی: از {total} قابلیت، {avail} مورد تست‌شده و در دسترس است. "
        "هیچ قابلیتی بدون تست واقعی «در دسترس» اعلام نشده است."
    )
    return "\n".join(out)


def change_greeting(registry: CapabilityRegistry, events: list[dict]) -> str | None:
    """Natural Persian greeting describing what changed since last visit."""
    if not events:
        return None
    newly_available = [e for e in events if e["new_state"] == "AVAILABLE"]
    newly_limited = [e for e in events if e["new_state"] == "AVAILABLE_WITH_LIMITATIONS"]
    newly_broken = [e for e in events if e["new_state"] in ("FAILED", "DEPENDENCY_MISSING")]
    newly_config = [e for e in events if e["new_state"] == "NOT_CONFIGURED"]

    def names(evs: list[dict]) -> str:
        out = []
        for e in evs:
            c = registry.get(e["capability_id"])
            out.append(c["name"] if c else e["capability_id"])
        return "، ".join(out)

    lines = ["خوش اومدی! از آخرین باری که اینجا بودی، محیط کاری من تغییر کرده:\n"]
    if newly_available:
        lines.append(f"✅ این قابلیت‌ها تازه تست و تأیید شده‌اند: {names(newly_available)}")
    if newly_limited:
        lines.append(f"⚠️ این قابلیت‌ها با محدودیت در دسترس‌اند: {names(newly_limited)}")
    if newly_broken:
        lines.append(f"❌ این قابلیت‌ها الان در دسترس نیستند: {names(newly_broken)}")
    if newly_config:
        lines.append(f"⚙️ این قابلیت‌ها هنوز پیکربندی نشده‌اند: {names(newly_config)}")

    # Suggested next step: highest-value unverified capability.
    caps = registry.all()
    next_step = None
    for c in caps:
        if c["state"] in ("NOT_TESTED", "NOT_CONFIGURED", "AVAILABLE_WITH_LIMITATIONS"):
            next_step = c
            break
    if next_step:
        lines.append(f"\nپیشنهاد قدم بعدی من: بررسی «{next_step['name']}» — "
                     f"وضعیت فعلی آن «{_STATE_FA.get(next_step['state'], next_step['state'])}» است.")
    else:
        lines.append("\nهمهٔ قابلیت‌های اصلی تست شده‌اند. بگو چه کاری انجام بدهم.")
    return "\n".join(lines)
