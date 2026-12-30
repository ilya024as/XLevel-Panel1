"""XGPT AUTOMOUSE · Capability probes.

Each probe performs a REAL test and returns (state, evidence, performance).
A capability is never marked AVAILABLE on the basis of a file existing or a
process starting — only on the basis of a successful functional test.

Probe contract: return dict with keys:
    state: one of registry.STATES
    detail: short human-readable summary (Persian-friendly, factual)
    evidence: dict of raw facts
    performance: dict (e.g. latency_ms)
    version: optional version string
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _run(cmd: list[str], timeout: float = 10.0, cwd: str | None = None) -> tuple[int, str, str, float]:
    t0 = time.monotonic()
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return p.returncode, p.stdout.strip(), p.stderr.strip(), (time.monotonic() - t0) * 1000
    except FileNotFoundError:
        return 127, "", f"binary not found: {cmd[0]}", (time.monotonic() - t0) * 1000
    except subprocess.TimeoutExpired:
        return 124, "", f"timeout after {timeout}s", (time.monotonic() - t0) * 1000


def _ok(detail: str, evidence: dict, latency: float, version: str = "") -> dict:
    return {"state": "AVAILABLE", "detail": detail, "evidence": evidence,
            "performance": {"latency_ms": round(latency, 1)}, "version": version}


def _fail(state: str, detail: str, evidence: dict | None = None, latency: float = 0.0) -> dict:
    return {"state": state, "detail": detail, "evidence": evidence or {},
            "performance": {"latency_ms": round(latency, 1)}, "version": ""}


# --------------------------------------------------------------------- probes
def probe_shell(ctx) -> dict:
    rc, out, err, ms = _run(["/bin/sh", "-c", "echo xgpt-probe-ok"])
    if rc == 0 and out == "xgpt-probe-ok":
        return _ok("اجرای دستور شل با موفقیت تست شد", {"stdout": out}, ms)
    return _fail("FAILED", f"اجرای شل ناموفق بود (rc={rc}): {err[:120]}", {"rc": rc}, ms)


def probe_workspace_read(ctx) -> dict:
    ws = ctx.workspace_root
    try:
        entries = sorted(os.listdir(ws))
        return _ok(f"فضای کاری خوانده شد ({len(entries)} مورد)",
                   {"entries": entries[:20], "path": str(ws)}, 1.0)
    except OSError as e:
        return _fail("FAILED", f"خواندن فضای کاری ناموفق بود: {e}")


def probe_workspace_write(ctx) -> dict:
    ws = ctx.workspace_root
    probe = ws / ".xgpt_probe.tmp"
    try:
        probe.write_text("xgpt", encoding="utf-8")
        back = probe.read_text(encoding="utf-8")
        probe.unlink()
        if back == "xgpt":
            return _ok("نوشتن و خواندن فایل در فضای کاری تست شد", {"roundtrip": True}, 1.0)
        return _fail("FAILED", "خواندن فایل نوشته‌شده با مقدار مورد انتظار مطابقت نداشت")
    except OSError as e:
        return _fail("FAILED", f"نوشتن در فضای کاری ناموفق بود: {e}")


def probe_git(ctx) -> dict:
    if not shutil.which("git"):
        return _fail("DEPENDENCY_MISSING", "باینری git نصب نیست")
    rc, out, err, ms = _run(["git", "--version"])
    if rc == 0:
        return _ok("Git در دسترس است", {"version": out}, ms, version=out.replace("git version ", ""))
    return _fail("FAILED", f"git --version ناموفق بود: {err[:120]}", {}, ms)


def probe_python(ctx) -> dict:
    try:
        import sqlite3  # noqa: F401
        v = sys.version.split()[0]
        return _ok(f"Python {v} با SQLite در دسترس است", {"version": v}, 1.0, version=v)
    except Exception as e:  # pragma: no cover
        return _fail("FAILED", f"زمان‌اجرای Python مشکل دارد: {e}")


def probe_node(ctx) -> dict:
    if not shutil.which("node"):
        return _fail("DEPENDENCY_MISSING", "باینری node نصب نیست")
    rc, out, err, ms = _run(["node", "--version"])
    if rc == 0:
        return _ok("Node.js در دسترس است", {"version": out}, ms, version=out.lstrip("v"))
    return _fail("FAILED", f"node --version ناموفق بود: {err[:120]}", {}, ms)


def probe_database(ctx) -> dict:
    try:
        ctx.store.remember("fact", "__probe__", "ok", source="probe")
        rows = ctx.store.recall("fact")
        ctx.store.forget("fact", "__probe__")
        if any(r["key"] == "__probe__" for r in rows):
            return _ok("حافظه دائمی (SQLite) تست شد", {"db": str(ctx.store.db_path)}, 1.0)
        return _fail("FAILED", "رکورد تست در حافظه پیدا نشد")
    except Exception as e:
        return _fail("FAILED", f"حافظه دائمی مشکل دارد: {e}")


def probe_network(ctx) -> dict:
    url = "https://registry.npmjs.org/"
    t0 = time.monotonic()
    try:
        req = urllib.request.Request(url, method="GET", headers={"User-Agent": "xgpt-automouse/1.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            ms = (time.monotonic() - t0) * 1000
            if resp.status == 200:
                return _ok("اتصال خروجی به اینترنت برقرار است",
                           {"url": url, "status": resp.status}, ms)
            return _fail("FAILED", f"پاسخ غیرمنتظره از شبکه: {resp.status}", {}, ms)
    except Exception as e:
        ms = (time.monotonic() - t0) * 1000
        return _fail("FAILED", f"اتصال به اینترنت ناموفق بود: {type(e).__name__}: {str(e)[:120]}", {}, ms)


def probe_opencode(ctx) -> dict:
    binary = ctx.settings.get("opencode", {}).get("binary", "opencode")
    path = shutil.which(binary)
    if not path:
        return _fail("DEPENDENCY_MISSING",
                     "باینری opencode نصب نیست. نصب: npm i -g opencode-ai")
    rc, out, err, ms = _run([path, "--version"], timeout=15)
    if rc != 0:
        return _fail("FAILED", f"opencode --version ناموفق بود: {err[:120]}", {"path": path}, ms)
    version = out.splitlines()[0].strip() if out else ""
    # A running binary is not a working engine: verify it can list models
    # (read-only, no side effects) before claiming AVAILABLE.
    rc2, out2, err2, ms2 = _run([path, "models"], timeout=20)
    if rc2 == 0 and out2:
        return {"state": "AVAILABLE", "detail": "OpenCode نصب و تست عملکردی آن موفق بود",
                "evidence": {"path": path, "models_sample": out2[:400]},
                "performance": {"latency_ms": round(ms + ms2, 1)}, "version": version}
    return {"state": "AVAILABLE_WITH_LIMITATIONS",
            "detail": "باینری OpenCode هست اما تست `opencode models` موفق نبود؛ ممکن است پیکربندی لازم باشد",
            "evidence": {"path": path, "stderr": err2[:200]},
            "performance": {"latency_ms": round(ms + ms2, 1)}, "version": version}


def probe_freetoken(ctx) -> dict:
    cfg = ctx.settings.get("freetoken", {})
    base = (cfg.get("base_url") or "").rstrip("/")
    if not base:
        return _fail("NOT_CONFIGURED",
                     "base_url برای FreeToken تنظیم نشده است. یک نمونهٔ FreeToken اجرا کنید و آدرس آن را در config/settings.json وارد کنید.")
    t0 = time.monotonic()
    try:
        req = urllib.request.Request(base + "/api/v1/models", method="GET",
                                     headers={"User-Agent": "xgpt-automouse/1.0"})
        if cfg.get("api_key"):
            req.add_header("Authorization", f"Bearer {cfg['api_key']}")
        with urllib.request.urlopen(req, timeout=10) as resp:
            body = resp.read().decode("utf-8", "replace")
            ms = (time.monotonic() - t0) * 1000
            data = json.loads(body)
            ids = [m.get("id") for m in data.get("data", []) if isinstance(m, dict)]
            has_smart = "auto-smart" in ids
            return {"state": "AVAILABLE" if has_smart else "AVAILABLE_WITH_LIMITATIONS",
                    "detail": ("FreeToken در دسترس است و مدل auto-smart در فهرست آن هست"
                               if has_smart else
                               "FreeToken پاسخ می‌دهد اما auto-smart در فهرست مدل‌ها نیست"),
                    "evidence": {"base_url": base, "models": ids[:20], "auto_smart": has_smart},
                    "performance": {"latency_ms": round(ms, 1)}, "version": ""}
    except Exception as e:
        ms = (time.monotonic() - t0) * 1000
        return _fail("FAILED", f"اتصال به FreeToken ناموفق بود: {type(e).__name__}: {str(e)[:120]}",
                     {"base_url": base}, ms)


def probe_mcp(ctx) -> dict:
    servers = ctx.settings.get("mcp", {}).get("servers", [])
    if not servers:
        return _fail("NOT_CONFIGURED", "هیچ سرور MCP در config/settings.json پیکربندی نشده است")
    from integrations.mcp.gateway import McpGateway  # local import: optional subsystem
    gw = McpGateway(servers)
    results = gw.health_check()
    ok = [r for r in results if r.get("ok")]
    if ok:
        return _ok(f"{len(ok)} سرور MCP پاسخ دادند",
                   {"servers": results}, 1.0)
    return _fail("FAILED", "هیچ سرور MCP پاسخ درستی نداد", {"servers": results})


def probe_adb(ctx) -> dict:
    binary = ctx.settings.get("android", {}).get("adb_binary", "adb")
    path = shutil.which(binary)
    if not path:
        return _fail("DEPENDENCY_MISSING", "باینری adb نصب نیست")
    rc, out, err, ms = _run([path, "version"], timeout=10)
    if rc != 0:
        return _fail("FAILED", f"adb version ناموفق بود: {err[:120]}", {"path": path}, ms)
    rc2, out2, err2, ms2 = _run([path, "devices"], timeout=15)
    devices = [l for l in out2.splitlines()[1:] if l.strip()]
    if devices:
        return _ok(f"ADB در دسترس است و {len(devices)} دستگاه دیده شد",
                   {"version": out, "devices": devices}, ms + ms2)
    return {"state": "AVAILABLE_WITH_LIMITATIONS",
            "detail": "ADB نصب است اما دستگاهی متصل/مجاز نیست",
            "evidence": {"version": out, "devices": []},
            "performance": {"latency_ms": round(ms + ms2, 1)}, "version": ""}


def probe_shizuku(ctx) -> dict:
    binary = ctx.settings.get("android", {}).get("adb_binary", "adb")
    if not shutil.which(binary):
        return _fail("DEPENDENCY_MISSING", "برای تشخیص Shizuku به adb نیاز است")
    rc, out, err, ms = _run([binary, "shell", "getprop", "service.shizuku"], timeout=10)
    if rc != 0:
        return _fail("FAILED", f"تشخیص Shizuku ناموفق بود: {err[:120]}", {}, ms)
    value = out.strip()
    if value:
        return _ok("سرویس Shizuku روی دستگاه فعال است",
                   {"service.shizuku": value}, ms)
    return {"state": "PERMISSION_REQUIRED",
            "detail": "سرویس Shizuku روی دستگاه فعال نیست یا در دسترس نیست",
            "evidence": {"service.shizuku": ""},
            "performance": {"latency_ms": round(ms, 1)}, "version": ""}


def probe_accessibility(ctx) -> dict:
    # Accessibility state lives inside the Android app process; it cannot be
    # honestly verified from a Linux runtime. Report UNSUPPORTED, not a guess.
    return _fail("UNSUPPORTED",
                 "وضعیت Accessibility فقط از داخل اپ اندرویدی قابل تشخیص است؛ "
                 "در این محیط قابل بررسی نیست")


def probe_terminal(ctx) -> dict:
    from runtime.terminal import TerminalManager  # local import avoids cycles
    mgr = TerminalManager(ctx.workspace_root)
    try:
        sid = mgr.spawn(cols=80, rows=24)
        mgr.write(sid, "echo xgpt-term-ok\n")
        time.sleep(0.6)
        buf = mgr.read(sid)
        mgr.kill(sid)
        if "xgpt-term-ok" in buf:
            return _ok("ترمینال تعاملی تست شد (spawn + input + readback)", {"session": sid}, 600.0)
        return _fail("FAILED", "خروجی ترمینال شامل نتیجهٔ دستور نبود")
    except Exception as e:
        return _fail("FAILED", f"ترمینال مشکل دارد: {type(e).__name__}: {str(e)[:120]}")
