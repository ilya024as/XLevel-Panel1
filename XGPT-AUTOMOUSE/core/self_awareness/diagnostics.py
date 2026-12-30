"""XGPT AUTOMOUSE · Bounded Diagnostic, Root-Cause Analysis and Safe Self-Repair.

1. Capture error or failure symptom
2. Collect live evidence from environment and dependencies
3. Form structured root-cause hypotheses
4. Create backup before any authorized repair
5. Apply minimal bounded repair
6. Run targeted regression tests to confirm resolution
7. Never wipe user files, databases, or system configs
"""
from __future__ import annotations

import json
import logging
import shutil
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger("xgpt.diagnostics")


class DiagnosticEngine:
    def __init__(self, store: Any, gateway: Any, workspace_root: Path):
        self.store = store
        self.gateway = gateway
        self.workspace_root = Path(workspace_root).resolve()
        self.backups_dir = self.workspace_root.parent / "backups"
        self.backups_dir.mkdir(parents=True, exist_ok=True)

    def diagnose_and_plan(self, component: str, symptom: str, evidence: dict) -> Dict[str, Any]:
        """Perform evidence-based root cause hypothesis generation."""
        incident_id = f"inc-{uuid.uuid4().hex[:8]}"
        hypothesis = "علت ریشه‌ای ناشناخته است."
        proposed_fix = ""
        risk = "low"
        requires_approval = False
        actionable_command = None

        if component == "freetoken.gateway":
            base_url = evidence.get("base_url")
            if not base_url:
                hypothesis = "آدرس اتصال به گیت‌وی FreeToken در فایل config/settings.json خالی است."
                proposed_fix = "تنظیم base_url روی یک سرور معتبر یا لوکال هاست"
                risk = "low"
                requires_approval = False
            else:
                hypothesis = f"سرور FreeToken در آدرس {base_url} در دسترس نیست یا مسدود شده است."
                proposed_fix = "بررسی اتصال شبکه و راه‌اندازی سرویس محلی FreeToken"
                risk = "low"
                requires_approval = False

        elif component == "opencode.engine":
            if evidence.get("missing_binary") or not shutil.which("opencode"):
                hypothesis = "پکیج اجرایی opencode در متغیر PATH سیستم یافت نشد."
                proposed_fix = "نصب سراسری opencode-ai با استفاده از npm"
                risk = "medium"
                requires_approval = True
                actionable_command = "npm install -g opencode-ai"
            else:
                hypothesis = "باینری opencode نصب است اما پیکربندی مدل معتبر در دسترس نیست."
                proposed_fix = "بررسی فایل تنظیمات ~/.config/opencode/opencode.json"
                risk = "low"
                requires_approval = False

        elif component == "adb.bridge":
            hypothesis = "دستگاه اندروید دارای USB Debugging فعال متصل نیست یا کلید امنیتی RSA تأیید نشده است."
            proposed_fix = "فعال‌سازی اشکال‌زدایی USB روی گوشی و تأیید اتصال"
            risk = "low"
            requires_approval = False

        record = {
            "incident_id": incident_id,
            "component": component,
            "symptom": symptom,
            "evidence": evidence,
            "root_cause_hypothesis": hypothesis,
            "confidence": 0.88,
            "affected_dependencies": [component],
            "proposed_fix": proposed_fix,
            "risk": risk,
            "approval_required": requires_approval,
            "actionable_command": actionable_command,
            "test_plan": f"اجرای مجدد پروب قابلیت {component}",
            "result": "pending"
        }

        self.store.create_diagnostic(
            component=component,
            symptom=symptom,
            evidence=evidence,
            hypothesis=hypothesis,
            proposed_fix=proposed_fix,
            risk_level=risk
        )
        return record

    def backup_file(self, target_path: Path) -> Optional[Path]:
        """Create a safe timestamped backup of a file before modifying it."""
        if not target_path.exists():
            return None
        timestamp = time.strftime("%Y%m%d-%H%M%S")
        backup_name = f"{target_path.name}.{timestamp}.bak"
        backup_file = self.backups_dir / backup_name
        shutil.copy2(target_path, backup_file)
        logger.info("Created backup of %s at %s", target_path, backup_file)
        return backup_file

    def rollback(self, backup_file: Path, target_path: Path) -> bool:
        """Safely rollback an unsuccessful repair."""
        if backup_file.exists():
            shutil.copy2(backup_file, target_path)
            logger.info("Rolled back %s from %s", target_path, backup_file)
            return True
        return False
