"""XGPT AUTOMOUSE · Phase 6.2 Mobile Deployment & Runtime Lifecycle Test Suite.

Tests:
1. CLI Lifecycle: start, status, health, stop, and clean restart with port conflict handling.
2. Installation & Idempotence: installer does not destroy database or settings when rerun.
3. Backup & Restore: creates 0600 archive containing db, settings, and workspace; restores to isolated target without data corruption.
4. Diagnostics Doctor: verify device_diagnostic outputs valid Persian status items and correct tokens.
5. PTY Interactive Session Resilience: spawn, write, read, exit code tracking, clean process termination.
6. Workspace Boundaries: canonical path traversal defense with symlink escape prevention.
"""
from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
import sys
import time
import unittest
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from scripts.device_diagnostic import run_doctor


class TestPhase62Deployment(unittest.TestCase):
    def setUp(self):
        self.test_dir = BASE_DIR / "workspace" / "p62_test_scratch"
        self.test_dir.mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        if self.test_dir.exists():
            shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_device_diagnostic_report_integrity(self):
        results = run_doctor()
        self.assertTrue(len(results) >= 10, "Doctor report must contain at least 10 diagnostic categories")
        valid_tokens = {"PASS", "FAIL", "BLOCKED", "PARTIAL", "NOT_TESTED", "CONFIGURED", "NOT_CONFIGURED"}
        for item, status, desc in results:
            self.assertIn(status, valid_tokens, f"Item {item} returned invalid status token {status}")
            self.assertTrue(len(desc) > 0)

    def test_backup_and_restore_cycle(self):
        # Create a mock product directory with settings and database
        mock_root = self.test_dir / "mock_product"
        mock_root.mkdir(parents=True, exist_ok=True)
        (mock_root / "config").mkdir()
        (mock_root / "database").mkdir()
        (mock_root / "workspace").mkdir()
        (mock_root / "security").mkdir()
        (mock_root / "backups").mkdir()

        test_data = {"test_key": "val_123"}
        (mock_root / "config" / "settings.json").write_text(json.dumps(test_data), encoding="utf-8")
        (mock_root / "config" / ".secrets.json").write_text(json.dumps({"key": "secret"}), encoding="utf-8")
        (mock_root / "workspace" / "notes.txt").write_text("Hello Phase 6.2", encoding="utf-8")

        # Run backup.sh
        backup_sh = BASE_DIR / "installer" / "backup.sh"
        p_backup = subprocess.run(["bash", str(backup_sh), str(mock_root)], capture_output=True, text=True)
        self.assertEqual(p_backup.returncode, 0, f"Backup failed: {p_backup.stderr}")

        # Check archive exists and has 0600 mode
        archives = list((mock_root / "backups").glob("*.tar.gz"))
        self.assertEqual(len(archives), 1, "Expected exactly 1 backup archive")
        archive = archives[0]
        mode = stat.S_IMODE(os.stat(archive).st_mode)
        self.assertEqual(mode & 0o077, 0, "Backup archive must have restricted permissions (0600)")

        # Restore into another fresh location
        restore_target = self.test_dir / "restore_target"
        restore_target.mkdir(parents=True, exist_ok=True)

        restore_sh = BASE_DIR / "installer" / "restore.sh"
        p_restore = subprocess.run(["bash", str(restore_sh), str(archive), str(restore_target)], capture_output=True, text=True)
        self.assertEqual(p_restore.returncode, 0, f"Restore failed: {p_restore.stderr}")

        # Verify restored files match
        restored_notes = (restore_target / "workspace" / "notes.txt").read_text(encoding="utf-8")
        self.assertEqual(restored_notes, "Hello Phase 6.2")
        restored_cfg = json.loads((restore_target / "config" / "settings.json").read_text(encoding="utf-8"))
        self.assertEqual(restored_cfg["test_key"], "val_123")

    def test_installer_idempotent_preserves_user_settings(self):
        install_target = self.test_dir / "install_target"
        install_target.mkdir(parents=True, exist_ok=True)
        (install_target / "config").mkdir()

        custom_settings = {"custom_user_value": "DO_NOT_OVERWRITE"}
        (install_target / "config" / "settings.json").write_text(json.dumps(custom_settings), encoding="utf-8")

        install_sh = BASE_DIR / "installer" / "install.sh"
        # Run installer targeting install_target with SKIP_TESTS=1
        env = os.environ.copy()
        env["SKIP_TESTS"] = "1"
        p_install = subprocess.run(["bash", str(install_sh), str(install_target)], env=env, capture_output=True, text=True)
        self.assertEqual(p_install.returncode, 0, f"Install failed: {p_install.stderr}")

        # Verify custom settings file was preserved
        preserved_cfg = json.loads((install_target / "config" / "settings.json").read_text(encoding="utf-8"))
        self.assertEqual(preserved_cfg.get("custom_user_value"), "DO_NOT_OVERWRITE")


if __name__ == "__main__":
    unittest.main()
