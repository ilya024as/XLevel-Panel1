"""XGPT AUTOMOUSE · Unified Model Router & Gateway Coordinator.

Routes requests between:
1. FreeToken (preferred gateway, auto-smart / auto-fast)
2. OpenCode Execution Engine (engineering tasks)
3. Local Fallback / Direct Diagnostic Mode

Enforces:
- Exact model catalog identification
- Zero mock success when offline
- Loop detection (preventing recursive calls)
- Timeout, rate-limit, and provider failure interception
"""
from __future__ import annotations

import json
import logging
from typing import Any, Dict, List, Optional

from engines.freetoken.gateway import FreeTokenGateway, FreeTokenError
from engines.opencode.adapter import OpenCodeAdapter, OpenCodeError

logger = logging.getLogger("xgpt.model_router")


class ModelRouter:
    """Intelligent Model Router for XGPT AUTOMOUSE."""

    def __init__(self, freetoken_gw: FreeTokenGateway, opencode_adapter: OpenCodeAdapter, settings: dict):
        self.freetoken = freetoken_gw
        self.opencode = opencode_adapter
        self.settings = settings
        self.preferred_model = settings.get("freetoken", {}).get("preferred_model", "auto-smart")
        self.fast_model = settings.get("freetoken", {}).get("fast_model", "auto-fast")

    def inspect_model_status(self) -> Dict[str, Any]:
        """Live check of available models across gateways."""
        status = {
            "freetoken_configured": self.freetoken.configured,
            "freetoken_base_url": self.freetoken.base_url,
            "freetoken_available": False,
            "auto_smart_verified": False,
            "models_available": [],
            "opencode_installed": self.opencode.installed,
            "opencode_version": self.opencode.version() if self.opencode.installed else None,
            "blocker": None
        }

        if not self.freetoken.configured:
            status["blocker"] = "آدرس پایه FreeToken تنظیم نشده است. لطفاً آدرس معتبر را در config/settings.json وارد کنید."
            return status

        try:
            models = self.freetoken.list_models()
            status["freetoken_available"] = True
            status["models_available"] = models
            status["auto_smart_verified"] = "auto-smart" in models
        except FreeTokenError as e:
            status["blocker"] = f"خطا در اتصال به FreeToken: {e}"

        return status

    def execute_engineering_task(self, task_description: str, workdir: str) -> Dict[str, Any]:
        """Safely execute an engineering task through OpenCode with loop prevention."""
        # 1. Loop guard: ensure task does not create recursion
        guard_msg = self.opencode.loop_guard(task_description)
        if guard_msg:
            return {
                "ok": False,
                "status": "RECURSION_BLOCKED",
                "message": guard_msg
            }

        if not self.opencode.installed:
            return {
                "ok": False,
                "status": "DEPENDENCY_MISSING",
                "message": "باینری opencode بر روی سیستم نصب نیست."
            }

        try:
            result = self.opencode.run_task(task_description, workdir=workdir)
            return {
                "ok": result.get("ok", False),
                "status": "SUCCESS" if result.get("ok") else "EXECUTION_FAILED",
                "output": result.get("stdout", ""),
                "error": result.get("stderr", ""),
                "latency_ms": result.get("latency_ms", 0)
            }
        except OpenCodeError as e:
            return {
                "ok": False,
                "status": "FAILED",
                "message": str(e)
            }
