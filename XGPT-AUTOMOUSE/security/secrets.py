"""XGPT AUTOMOUSE · Secure Secret Storage Engine.

Safely manages sensitive API keys and provider tokens:
- Stores secrets in an isolated, restricted-permission file (.secrets.json, chmod 0600).
- Never writes plaintext API keys into public config/settings.json or git tracking.
- Masking helper guarantees keys are masked (••••••••<last4>).
- Safe replacement: when frontend sends unchanged masked key (starts with ••••), existing key is preserved.
- Empty key submission securely deletes/clears the secret.
- In Termux / Android non-rooted environments where hardware keystore is not directly accessible
  from Python userspace, isolated POSIX permissions (0600 in user home) provide the strongest feasible
  backend protection. Documented limitation: not hardware-keystore backed.
"""
from __future__ import annotations

import json
import os
import stat
from pathlib import Path
from typing import Dict, Optional


class SecretStore:
    def __init__(self, secrets_path: Path):
        self.path = Path(secrets_path).resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_file()

    def _ensure_file(self):
        if not self.path.is_file():
            self.path.write_text("{}", encoding="utf-8")
            try:
                os.chmod(self.path, stat.S_IRUSR | stat.S_IWUSR)  # 0600
            except OSError:
                pass

    def _load(self) -> Dict[str, str]:
        self._ensure_file()
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:
            return {}

    def _save(self, data: Dict[str, str]):
        # Write atomically via temp file
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        try:
            os.chmod(tmp, stat.S_IRUSR | stat.S_IWUSR)
        except OSError:
            pass
        tmp.replace(self.path)

    def get(self, key: str) -> str:
        return self._load().get(key, "")

    def set(self, key: str, value: str):
        data = self._load()
        if not value:
            data.pop(key, None)
        else:
            data[key] = value
        self._save(data)

    def mask(self, key: str) -> str:
        secret = self.get(key)
        if not secret:
            return ""
        if len(secret) <= 4:
            return "••••••••"
        return "••••••••" + secret[-4:]

    def is_masked_placeholder(self, val: str) -> bool:
        return bool(val and val.startswith("••••"))
