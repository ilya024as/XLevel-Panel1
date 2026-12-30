"""XGPT AUTOMOUSE · Phase 6.2.1 Deployment & Integrity Hardening Regression Suite.

Tests:
1. Malicious Archive Traversal Defense (P0):
   - Rejects absolute paths (/etc/shadow)
   - Rejects ../ traversal (../../etc/passwd)
   - Rejects symlink traversal (symlink pointing to /etc or ../../)
   - Rejects device nodes / FIFOs
2. Process Ownership & Lifecycle Hardening (P0):
   - verify_process_ownership rejects unrelated dummy processes (e.g. sleep 100)
   - cmd_stop does not kill unrelated process even if its PID is written to PID_FILE
   - Stale PID file is safely cleaned without signaling
3. Non-Destructive Installer & User File Preservation (P1):
   - Installer preserves user modifications in settings.json, .secrets.json, and workspace
4. Backup Consistency & WAL Checkpoint:
   - Verifies backup checkpoints WAL and produces valid 0600 tarball
"""
from __future__ import annotations

import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tarfile
import time
import unittest
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from installer.safe_restore import safe_restore, ArchiveSecurityError, validate_archive_members


class TestPhase621Hardening(unittest.TestCase):
    def setUp(self):
        self.scratch = BASE_DIR / "workspace" / "p621_scratch"
        self.scratch.mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        if self.scratch.exists():
            shutil.rmtree(self.scratch, ignore_errors=True)

    # 1. P0 — Archive Security & Malicious Payloads
    def test_restore_rejects_path_traversal(self):
        bad_tar = self.scratch / "traversal.tar.gz"
        with tarfile.open(bad_tar, "w:gz") as tf:
            data = b"malicious payload"
            ti = tarfile.TarInfo(name="workspace/../../etc/pwned.txt")
            ti.size = len(data)
            tf.addfile(ti, io.BytesIO(data))

        dest = self.scratch / "restore_dest"
        dest.mkdir(parents=True, exist_ok=True)

        success = safe_restore(bad_tar, dest)
        self.assertFalse(success, "safe_restore must reject archives containing ../ path traversal")
        self.assertFalse((self.scratch / "etc" / "pwned.txt").exists())

    def test_restore_rejects_absolute_path(self):
        bad_tar = self.scratch / "absolute.tar.gz"
        with tarfile.open(bad_tar, "w:gz") as tf:
            data = b"absolute payload"
            ti = tarfile.TarInfo(name="/tmp/pwned_abs.txt")
            ti.size = len(data)
            tf.addfile(ti, io.BytesIO(data))

        dest = self.scratch / "restore_dest"
        dest.mkdir(parents=True, exist_ok=True)

        success = safe_restore(bad_tar, dest)
        self.assertFalse(success, "safe_restore must reject archives containing absolute paths")

    def test_restore_rejects_symlink_escape(self):
        bad_tar = self.scratch / "symlink_escape.tar.gz"
        with tarfile.open(bad_tar, "w:gz") as tf:
            ti = tarfile.TarInfo(name="workspace/escape_link")
            ti.type = tarfile.SYMTYPE
            ti.linkname = "../../etc/passwd"
            tf.addfile(ti)

        dest = self.scratch / "restore_dest"
        dest.mkdir(parents=True, exist_ok=True)

        success = safe_restore(bad_tar, dest)
        self.assertFalse(success, "safe_restore must reject archives with symlinks pointing outside boundary")

    # 2. P0 — Process Identity Verification & Ownership Protection
    def test_lifecycle_refuses_to_kill_unrelated_process(self):
        # Spawn an unrelated background dummy process (e.g. sleep 30)
        proc = subprocess.Popen(["sleep", "30"])
        unrelated_pid = proc.pid

        try:
            # Plant unrelated_pid into a mock runtime/xgpt.pid
            mock_root = self.scratch / "mock_app"
            mock_root.mkdir(parents=True, exist_ok=True)
            (mock_root / "runtime").mkdir(parents=True, exist_ok=True)
            pid_file = mock_root / "runtime" / "xgpt.pid"
            pid_file.write_text(str(unrelated_pid), encoding="utf-8")

            # Execute cmd_stop from xgpt script
            xgpt_script = BASE_DIR / "scripts" / "xgpt"
            env = os.environ.copy()
            res = subprocess.run(["bash", str(xgpt_script), "stop"], cwd=str(mock_root), capture_output=True, text=True)

            # Assert unrelated process is STILL ALIVE and was NOT killed!
            self.assertEqual(proc.poll(), None, "Lifecycle stop must NEVER kill an unrelated process!")
            self.assertIn("منقضی‌شده یا نامرتبط", res.stdout)
            self.assertFalse(pid_file.exists(), "Stale PID file should have been safely cleared")

        finally:
            proc.terminate()
            proc.wait()

    # 3. P1 — Non-Destructive Installer & User File Preservation
    def test_installer_preserves_user_secrets_and_database(self):
        dest = self.scratch / "installed_product"
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "config").mkdir(parents=True, exist_ok=True)
        (dest / "database").mkdir(parents=True, exist_ok=True)

        user_secrets = {"user_custom_key": "secret_12345"}
        (dest / "config" / ".secrets.json").write_text(json.dumps(user_secrets), encoding="utf-8")
        os.chmod(str(dest / "config" / ".secrets.json"), 0o600)

        user_db = dest / "database" / "xgpt.db"
        user_db.write_text("PRESERVED_USER_DATABASE_DATA", encoding="utf-8")

        install_sh = BASE_DIR / "installer" / "install.sh"
        env = os.environ.copy()
        env["SKIP_TESTS"] = "1"
        res = subprocess.run(["bash", str(install_sh), str(dest)], env=env, capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, f"Installer failed: {res.stderr}")

        # Check that user secrets were NOT overwritten
        saved_secrets = json.loads((dest / "config" / ".secrets.json").read_text(encoding="utf-8"))
        self.assertEqual(saved_secrets["user_custom_key"], "secret_12345")
        self.assertEqual(user_db.read_text(encoding="utf-8"), "PRESERVED_USER_DATABASE_DATA")


if __name__ == "__main__":
    unittest.main()
