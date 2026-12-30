"""XGPT AUTOMOUSE · Capability registry.

Persistent, structured registry of everything the assistant can (or cannot)
do. A capability only becomes AVAILABLE after a real test succeeds. States
are evidence-based; every transition is recorded as an event so the
assistant can explain what changed since the user last visited.
"""
from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timezone

STATES = (
    "AVAILABLE",
    "AVAILABLE_WITH_LIMITATIONS",
    "PERMISSION_REQUIRED",
    "DEPENDENCY_MISSING",
    "NOT_CONFIGURED",
    "FAILED",
    "NOT_TESTED",
    "UNSUPPORTED",
    "UNKNOWN",
    "NOT_INSTALLED",
    "UNAVAILABLE",
    "FUNCTIONALLY_TESTED",
    "END_TO_END_VERIFIED",
)

# Capability definitions: what exists, what it needs, how it is tested.
# `probe` names a function in probes.py that performs the real test.
CAPABILITY_DEFINITIONS: list[dict] = [
    {
        "id": "shell.execution",
        "name": "اجرای دستورات شل",
        "description": "اجرای دستورات سیستم از طریق ترمینال مدیریت‌شده",
        "implementation": "runtime/terminal.py (subprocess)",
        "dependencies": ["python3"],
        "permissions": ["workspace"],
        "security_level": "medium",
        "operations": ["run_command", "interactive_session", "cancel"],
        "probe": "probe_shell",
        "limitations": "دستورات پرریسک نیازمند تأیید کاربر هستند",
    },
    {
        "id": "workspace.read",
        "name": "خواندن فایل‌های فضای کاری",
        "description": "بررسی و خواندن فایل‌های پروژه در فضای کاری مجاز",
        "implementation": "runtime/assistant.py (workspace browser)",
        "dependencies": ["python3"],
        "permissions": ["workspace"],
        "security_level": "low",
        "operations": ["list_files", "read_file", "git_status"],
        "probe": "probe_workspace_read",
        "limitations": "فقط داخل مسیر فضای کاری؛ مسیرهای مسدودشده خوانده نمی‌شوند",
    },
    {
        "id": "workspace.write",
        "name": "ویرایش فایل‌های فضای کاری",
        "description": "ایجاد و ویرایش فایل در فضای کاری مجاز",
        "implementation": "runtime/assistant.py (workspace editor)",
        "dependencies": ["python3"],
        "permissions": ["workspace"],
        "security_level": "medium",
        "operations": ["create_file", "edit_file"],
        "probe": "probe_workspace_write",
        "limitations": "حذف فایل کاربر هرگز خودکار انجام نمی‌شود",
    },
    {
        "id": "git.available",
        "name": "Git",
        "description": "بررسی وضعیت ریپو، دیف و تاریخچه",
        "implementation": "subprocess: git",
        "dependencies": ["git"],
        "permissions": ["workspace"],
        "security_level": "low",
        "operations": ["status", "diff", "log"],
        "probe": "probe_git",
        "limitations": "",
    },
    {
        "id": "python.runtime",
        "name": "زمان‌اجرای Python",
        "description": "اجرای کد و تست‌های Python",
        "implementation": "subprocess: python3",
        "dependencies": ["python3"],
        "permissions": ["workspace"],
        "security_level": "low",
        "operations": ["run_script", "run_tests"],
        "probe": "probe_python",
        "limitations": "",
    },
    {
        "id": "node.runtime",
        "name": "زمان‌اجرای Node.js",
        "description": "اجرای کد و ابزارهای Node.js",
        "implementation": "subprocess: node",
        "dependencies": ["node"],
        "permissions": ["workspace"],
        "security_level": "low",
        "operations": ["run_script", "npm"],
        "probe": "probe_node",
        "limitations": "",
    },
    {
        "id": "database.sqlite",
        "name": "حافظه دائمی (SQLite)",
        "description": "ذخیره‌سازی حافظه، رجیستری قابلیت‌ها و سوابق",
        "implementation": "core/memory/store.py",
        "dependencies": ["python3"],
        "permissions": ["workspace"],
        "security_level": "low",
        "operations": ["remember", "recall", "audit"],
        "probe": "probe_database",
        "limitations": "",
    },
    {
        "id": "network.egress",
        "name": "دسترسی به شبکه",
        "description": "اتصال خروجی به اینترنت برای گیت‌وی مدل و ابزارها",
        "implementation": "urllib",
        "dependencies": [],
        "permissions": ["network"],
        "security_level": "low",
        "operations": ["http_get", "http_post"],
        "probe": "probe_network",
        "limitations": "برخی شبکه‌ها خروجی را محدود می‌کنند",
    },
    {
        "id": "opencode.engine",
        "name": "موتور مهندسی OpenCode",
        "description": "اجرای وظایف برنامه‌نویسی با OpenCode",
        "implementation": "engines/opencode/adapter.py",
        "dependencies": ["opencode"],
        "permissions": ["workspace"],
        "security_level": "medium",
        "operations": ["run_task", "inspect_repo", "run_tests"],
        "probe": "probe_opencode",
        "limitations": "بدون باینری opencode نصب‌شده، این قابلیت در دسترس نیست",
    },
    {
        "id": "freetoken.gateway",
        "name": "گیت‌وی مدل FreeToken",
        "description": "مدل‌های رایگان از طریق API سازگار با OpenAI (auto-smart / auto-fast)",
        "implementation": "engines/freetoken/gateway.py",
        "dependencies": ["freetoken instance"],
        "permissions": ["network"],
        "security_level": "low",
        "operations": ["chat", "stream", "list_models", "tool_call"],
        "probe": "probe_freetoken",
        "limitations": "نیازمند نمونهٔ در حال اجرا یا base_url معتبر",
    },
    {
        "id": "mcp.gateway",
        "name": "گیت‌وی MCP",
        "description": "اتصال به سرورهای MCP و اجرای ابزارهای آن‌ها",
        "implementation": "integrations/mcp/gateway.py",
        "dependencies": ["mcp server"],
        "permissions": ["workspace"],
        "security_level": "medium",
        "operations": ["discover", "list_tools", "call_tool"],
        "probe": "probe_mcp",
        "limitations": "هنوز سروری پیکربندی نشده است",
    },
    {
        "id": "adb.bridge",
        "name": "پل ADB",
        "description": "اتصال به دستگاه اندرویدی از طریق ADB",
        "implementation": "integrations/android/adb.py",
        "dependencies": ["adb"],
        "permissions": ["android"],
        "security_level": "medium",
        "operations": ["devices", "shell", "pull", "push"],
        "probe": "probe_adb",
        "limitations": "نیازمند adb و دستگاه مجاز (authorized)",
    },
    {
        "id": "shizuku.service",
        "name": "سرویس Shizuku",
        "description": "تشخیص و استفاده از Shizuku برای اجرای privileged",
        "implementation": "integrations/android/shizuku.py",
        "dependencies": ["adb", "shizuku app"],
        "permissions": ["android"],
        "security_level": "high",
        "operations": ["detect", "permission_state", "uid"],
        "probe": "probe_shizuku",
        "limitations": "Shizuku به‌خودی‌خود root نیست؛ هویت اجرا باید گزارش شود",
    },
    {
        "id": "android.accessibility",
        "name": "Accessibility اندروید",
        "description": "تعامل assistive از طریق AccessibilityService",
        "implementation": "integrations/android/accessibility.py",
        "dependencies": ["android app"],
        "permissions": ["android"],
        "security_level": "high",
        "operations": ["status", "opt_in"],
        "probe": "probe_accessibility",
        "limitations": "فقط با opt-in صریح کاربر؛ هرگز مخفیانه",
    },
    {
        "id": "terminal.session",
        "name": "ترمینال تعاملی",
        "description": "ترمینال واقعی متصل به زمان‌اجرای مدیریت‌شده",
        "implementation": "runtime/terminal.py",
        "dependencies": ["python3"],
        "permissions": ["workspace"],
        "security_level": "medium",
        "operations": ["spawn", "input", "resize", "scrollback"],
        "probe": "probe_terminal",
        "limitations": "",
    },
]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class CapabilityRegistry:
    """SQLite-backed registry with change-event tracking."""

    def __init__(self, conn: sqlite3.Connection):
        self._conn = conn
        self._lock = threading.Lock()
        self._seed()

    def _seed(self) -> None:
        with self._lock:
            for d in CAPABILITY_DEFINITIONS:
                self._conn.execute(
                    """INSERT OR IGNORE INTO capability_registry
                       (id, name, description, implementation, dependencies_json,
                        permissions_json, security_level, operations_json, limitations)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (d["id"], d["name"], d["description"], d["implementation"],
                     json.dumps(d["dependencies"], ensure_ascii=False),
                     json.dumps(d["permissions"], ensure_ascii=False),
                     d["security_level"],
                     json.dumps(d["operations"], ensure_ascii=False),
                     d["limitations"]),
                )
            self._conn.commit()

    # --------------------------------------------------------------- queries
    def all(self) -> list[dict]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM capability_registry ORDER BY id"
            ).fetchall()
        return [self._row(r) for r in rows]

    def get(self, capability_id: str) -> dict | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM capability_registry WHERE id = ?", (capability_id,)
            ).fetchone()
        return self._row(row) if row else None

    def by_state(self, state: str) -> list[dict]:
        return [c for c in self.all() if c["state"] == state]

    def events_since(self, since_iso: str) -> list[dict]:
        with self._lock:
            rows = self._conn.execute(
                """SELECT * FROM capability_events
                   WHERE created_at > ? ORDER BY created_at""",
                (since_iso,),
            ).fetchall()
        return [dict(r) for r in rows]

    def last_event_time(self) -> str | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT MAX(created_at) AS t FROM capability_events"
            ).fetchone()
        return row["t"] if row and row["t"] else None

    # --------------------------------------------------------------- updates
    def record_test(self, capability_id: str, state: str, test_result: dict,
                    performance: dict | None = None, version: str = "") -> dict | None:
        """Record a probe outcome. Returns the change event if state changed."""
        if state not in STATES:
            state = "UNKNOWN"
        with self._lock:
            row = self._conn.execute(
                "SELECT state, failure_history_json FROM capability_registry WHERE id = ?",
                (capability_id,),
            ).fetchone()
            if row is None:
                return None
            old_state = row["state"]
            failures = json.loads(row["failure_history_json"] or "[]")
            if state in ("FAILED", "DEPENDENCY_MISSING", "NOT_CONFIGURED"):
                failures.append({"at": _now(), "state": state,
                                 "detail": str(test_result.get("detail", ""))[:300]})
                failures = failures[-20:]
            self._conn.execute(
                """UPDATE capability_registry
                   SET state = ?, last_verified_at = ?, test_result_json = ?,
                       performance_json = ?, failure_history_json = ?,
                       version = ?, updated_at = datetime('now')
                   WHERE id = ?""",
                (state, _now(), json.dumps(test_result, ensure_ascii=False),
                 json.dumps(performance or {}, ensure_ascii=False),
                 json.dumps(failures, ensure_ascii=False), version, capability_id),
            )
            event = None
            if old_state != state:
                self._conn.execute(
                    """INSERT INTO capability_events(capability_id, old_state, new_state, detail)
                       VALUES (?, ?, ?, ?)""",
                    (capability_id, old_state, state,
                     str(test_result.get("detail", ""))[:300]),
                )
                event = {"capability_id": capability_id, "old_state": old_state,
                         "new_state": state, "at": _now()}
            self._conn.commit()
            return event

    @staticmethod
    def _row(row: sqlite3.Row) -> dict:
        d = dict(row)
        d["dependencies"] = json.loads(d.pop("dependencies_json") or "[]")
        d["permissions"] = json.loads(d.pop("permissions_json") or "[]")
        d["operations"] = json.loads(d.pop("operations_json") or "[]")
        d["test_result"] = json.loads(d.pop("test_result_json") or "{}")
        d["performance"] = json.loads(d.pop("performance_json") or "{}")
        d["failure_history"] = json.loads(d.pop("failure_history_json") or "[]")
        return d
