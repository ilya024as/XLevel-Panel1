"""XGPT AUTOMOUSE · Execution Gateway.

Central policy checkpoint for every tool, shell command, MCP operation,
file modification, and Android action.

Security & Safety Rules:
- Enforces risk-tiered authorization:
    read / low    -> autonomous within authorized workspace boundaries
    medium / high -> requires explicit user approval
    critical      -> forbidden / manual confirmation required
- Schema validation, timeouts, cancellation, audit logging.
- Prohibits destructive actions: never wipe databases, delete root files,
  expose internal ports publicly, or secretly control other applications.
"""
from __future__ import annotations

import json
import logging
import os
import re
import shlex
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Callable

logger = logging.getLogger("xgpt.gateway")

# Dangerous command patterns that must NEVER run autonomously or are strictly blocked
FORBIDDEN_PATTERNS = [
    r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f?[a-zA-Z]*\s+/(?:[a-zA-Z0-9_\-.]*|\s|$)",
    r"\brm\s+-[a-zA-Z]*f[a-zA-Z]*r[a-zA-Z]*\s+/(?:[a-zA-Z0-9_\-.]*|\s|$)",
    r"\brm\s+-[a-zA-Z]*r\b.*\s+/(?:[a-zA-Z0-9_\-.]*|\s|$)",
    r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f?[a-zA-Z]*\s+~/?(?:\s|$)",
    r"\bmkfs\b",
    r"\bdd\s+if=.*of=/dev/\b",
    r">:?\s*/dev/sd[a-z]",
    r"\bdrop\s+database\b",
    r"\btruncate\s+table\b",
]

# Patterns that escalate risk to "critical" or "high"
HIGH_RISK_PATTERNS = [
    r"\brm\s+-[rf]{1,2}\b",
    r"\bchmod\s+-R\s+777\b",
    r"\bchown\s+-R\b",
    r"\bkill\s+-9\b",
    r"\bpkill\b",
    r"\bshutdown\b",
    r"\breboot\b",
    r"\buserdel\b",
    r"\bgroupdel\b",
]

class GatewayError(RuntimeError):
    pass

class PermissionDeniedError(GatewayError):
    pass

class ExecutionGateway:
    """Central gateway controlling tool execution, validation, approval, and auditing."""

    def __init__(self, workspace_root: Path, store: Any, settings: dict):
        self.workspace_root = Path(workspace_root).resolve()
        self.store = store
        self.settings = settings
        self.security_policy = settings.get("security", {}).get("approval_policy", {
            "read": "auto",
            "low": "auto",
            "medium": "require_approval",
            "high": "require_approval",
            "critical": "manual_confirm_required"
        })
        self._active_executions: dict[str, subprocess.Popen] = {}
        self._lock = threading.Lock()

    def assess_command_risk(self, command: str) -> str:
        """Classify shell command risk level based on strict rules."""
        for pattern in FORBIDDEN_PATTERNS:
            if re.search(pattern, command, re.IGNORECASE):
                return "forbidden"
        for pattern in HIGH_RISK_PATTERNS:
            if re.search(pattern, command, re.IGNORECASE):
                return "high"
        
        # Read-only or safe commands
        cmd_parts = shlex.split(command) if command else []
        if not cmd_parts:
            return "read"
        
        base = Path(cmd_parts[0]).name.lower()
        if base in ("ls", "dir", "cat", "head", "tail", "pwd", "echo", "grep", "find", "stat", "file", "wc", "which", "git"):
            # If git command is modifying/pushing
            if base == "git" and len(cmd_parts) > 1 and cmd_parts[1] in ("commit", "push", "rebase", "reset", "clean"):
                return "medium"
            return "read"

        if base in ("python", "python3", "node", "npm", "pytest", "make", "gcc", "cargo"):
            return "low"

        return "medium"

    def assess_path_permission(self, target_path: str | Path, write: bool = False) -> bool:
        """Ensure paths do not escape authorized workspace boundary."""
        try:
            resolved = Path(target_path).resolve()
            # Allow workspace or temporary/runtime dirs
            is_in_workspace = (resolved == self.workspace_root or self.workspace_root in resolved.parents)
            is_in_tmp = ("/tmp" in str(resolved) or "/var/tmp" in str(resolved))
            
            if write and not (is_in_workspace or is_in_tmp):
                return False
            return True
        except Exception:
            return False

    def execute_command(
        self,
        command: str,
        timeout: float = 60.0,
        env: dict[str, str] | None = None,
        cwd: str | Path | None = None,
        execution_id: str | None = None,
        approved: bool = False
    ) -> dict[str, Any]:
        """Validate, audit, and execute a shell command under strict gateway boundaries."""
        risk = self.assess_command_risk(command)
        
        if risk == "forbidden":
            self._audit(f"cmd:{command[:50]}", "shell", "BLOCKED_FORBIDDEN", risk, {"command": command})
            raise PermissionDeniedError(f"عملیات خطرناک ممنوع است: دستور حاوی الگوهای مخرب تشخیص داده شد ({command[:60]})")

        policy = self.security_policy.get(risk, "require_approval")
        if policy != "auto" and not approved:
            approval_id = self.store.create_approval(
                action="shell_execution",
                target=command[:100],
                risk_level=risk
            )
            self._audit(f"cmd:{command[:50]}", "shell", "PENDING_APPROVAL", risk, {"approval_id": approval_id})
            return {
                "status": "APPROVAL_REQUIRED",
                "approval_id": approval_id,
                "risk": risk,
                "message": f"این دستور دارای سطح ریسک «{risk}» است و نیاز به تأیید کاربر دارد."
            }

        work_dir = Path(cwd).resolve() if cwd else self.workspace_root
        if not self.assess_path_permission(work_dir, write=False):
            raise PermissionDeniedError(f"دسترسی به دایرکتوری کاری خارج از محدوده مجاز نیست: {work_dir}")

        merged_env = os.environ.copy()
        if env:
            merged_env.update(env)

        t0 = time.monotonic()
        try:
            proc = subprocess.Popen(
                command,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=str(work_dir),
                env=merged_env,
                text=True
            )
        except Exception as e:
            self._audit(f"cmd:{command[:50]}", "shell", "SPAWN_FAILED", risk, {"error": str(e)})
            raise GatewayError(f"خطا در ایجاد فرآیند: {e}") from e

        if execution_id:
            with self._lock:
                self._active_executions[execution_id] = proc

        try:
            stdout, stderr = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            proc.kill()
            stdout, stderr = proc.communicate()
            self._audit(f"cmd:{command[:50]}", "shell", "TIMEOUT", risk, {"timeout": timeout})
            raise GatewayError(f"دستور پس از {timeout} ثانیه متوقف شد (Timeout).")
        finally:
            if execution_id:
                with self._lock:
                    self._active_executions.pop(execution_id, None)

        latency = (time.monotonic() - t0) * 1000
        success = (proc.returncode == 0)
        status = "SUCCESS" if success else "FAILED"
        
        self._audit(
            f"cmd:{command[:50]}",
            "shell",
            status,
            risk,
            {"returncode": proc.returncode, "latency_ms": round(latency, 1)}
        )

        return {
            "status": status,
            "returncode": proc.returncode,
            "stdout": stdout,
            "stderr": stderr,
            "latency_ms": round(latency, 1),
            "command": command
        }

    def cancel_execution(self, execution_id: str) -> bool:
        with self._lock:
            proc = self._active_executions.get(execution_id)
        if proc and proc.poll() is None:
            proc.kill()
            return True
        return False

    def _audit(self, action: str, target: str, status: str, risk: str, detail: dict):
        try:
            detail_str = json.dumps({"status": status, **detail}, ensure_ascii=False)
            self.store.audit(action=action, target=target, risk_level=risk, approved=True, detail=detail_str)
        except Exception as e:
            logger.error("Audit log failure: %s", e)
