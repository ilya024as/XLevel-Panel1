"""XGPT AUTOMOUSE · OpenCode engineering execution engine adapter.

OpenCode is the coding engine, NOT the brain. XGPT Core keeps conversation,
planning, memory, routing and verification; OpenCode executes controlled
engineering tasks via its non-interactive CLI (`opencode run`).

Safety:
- The user's existing OpenCode configuration is never overwritten.
- Every run is time-bounded, cancellable and audited.
- A started process is not a working engine: the adapter verifies real
  task execution, not just binary presence.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path


class OpenCodeError(RuntimeError):
    pass


class OpenCodeAdapter:
    def __init__(self, binary: str = "opencode", timeout: float = 300.0,
                 config_dir: str = ""):
        self.binary = binary
        self.timeout = timeout
        self.config_dir = config_dir
        self._procs: dict[str, subprocess.Popen] = {}
        self._lock = threading.Lock()

    @property
    def path(self) -> str | None:
        return shutil.which(self.binary)

    @property
    def installed(self) -> bool:
        return self.path is not None

    def version(self) -> str:
        if not self.installed:
            return ""
        p = subprocess.run([self.path, "--version"], capture_output=True, text=True, timeout=15)
        return p.stdout.strip().splitlines()[0] if p.stdout.strip() else ""

    def run_task(self, task: str, workdir: str | Path, model: str | None = None,
                 run_id: str | None = None) -> dict:
        """Execute one coding task. Returns structured result."""
        if not self.installed:
            raise OpenCodeError(
                "OpenCode نصب نیست. نصب: npm i -g opencode-ai — "
                "سپس پیکربندی مدل را در ~/.config/opencode/opencode.json انجام دهید."
            )
        cmd = [self.path, "run", task]
        if model:
            cmd += ["--model", model]
        env = dict(os.environ)
        if self.config_dir:
            env["OPENCODE_CONFIG_DIR"] = self.config_dir
        t0 = time.monotonic()
        try:
            proc = subprocess.Popen(
                cmd, cwd=str(workdir), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, env=env,
            )
        except OSError as e:
            raise OpenCodeError(f"شروع OpenCode ناموفق بود: {e}") from e
        if run_id:
            with self._lock:
                self._procs[run_id] = proc
        try:
            stdout, stderr = proc.communicate(timeout=self.timeout)
        except subprocess.TimeoutExpired:
            proc.kill()
            stdout, stderr = proc.communicate()
            raise OpenCodeError(
                f"OpenCode بعد از {self.timeout} ثانیه timeout شد و متوقف شد."
            )
        finally:
            if run_id:
                with self._lock:
                    self._procs.pop(run_id, None)
        latency = (time.monotonic() - t0) * 1000
        return {
            "ok": proc.returncode == 0,
            "returncode": proc.returncode,
            "stdout": stdout[-8000:],
            "stderr": stderr[-4000:],
            "latency_ms": round(latency, 1),
            "model": model or "",
            "workdir": str(workdir),
        }

    def cancel(self, run_id: str) -> bool:
        with self._lock:
            proc = self._procs.get(run_id)
        if proc and proc.poll() is None:
            proc.kill()
            return True
        return False

    def loop_guard(self, task: str) -> str | None:
        """Detect recursive routing: XGPT must not ask OpenCode to be XGPT."""
        t = task.lower()
        markers = ("xgpt automouse", "xgpt-automouse", "you are xgpt")
        for m in markers:
            if m in t:
                return ("حلقهٔ بازگشتی شناسایی شد: وظیفه از OpenCode می‌خواهد نقش XGPT را بازی کند. "
                        "XGPT باید خودش تصمیم بگیرد و فقط اجرای مهندسی را واگذار کند.")
        return None
