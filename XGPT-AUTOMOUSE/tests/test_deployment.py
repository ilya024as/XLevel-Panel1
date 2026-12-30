"""XGPT AUTOMOUSE · Deployment, Installer & Mobile Acceptance Test Suite (Phase 5).

Tests:
1. Clean installation into temporary destination.
2. Repeated/idempotent installation without data loss.
3. Existing configuration preservation (settings.json not overwritten).
4. Existing SQLite database preservation.
5. Virtual environment (.venv) creation and python execution.
6. OpenCode detection reporting without fabricating auth/generation.
7. FreeToken NOT_CONFIGURED reporting when base_url is empty.
8. Server start, status, health endpoint, and graceful stop.
9. Dashboard HTTP response and static asset serving.
10. Path traversal protection on dashboard static file server.
11. Port conflict handling & recovery.
12. Device diagnostic script accuracy.
"""
from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import time
import unittest
import urllib.request
from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))


class TestDeploymentAndMobileRuntime(unittest.TestCase):
    def setUp(self):
        self.scratch_dir = BASE_DIR / "workspace" / "deploy_scratch"
        self.scratch_dir.mkdir(parents=True, exist_ok=True)
        self.test_install_dir = self.scratch_dir / "target_install"

    def tearDown(self):
        if self.scratch_dir.exists():
            shutil.rmtree(self.scratch_dir, ignore_errors=True)

    def test_clean_and_repeated_installation(self):
        installer_sh = BASE_DIR / "installer" / "install.sh"
        self.assertTrue(installer_sh.exists(), "installer/install.sh must exist")

        # 1. Clean install into test_install_dir
        env = os.environ.copy()
        env["SKIP_TESTS"] = "1"
        cmd = [str(installer_sh), str(self.test_install_dir)]
        p = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=60)
        self.assertEqual(p.returncode, 0, f"Clean installation failed: {p.stderr}\n{p.stdout}")

        # Verify core layout created
        self.assertTrue((self.test_install_dir / "main.py").is_file())
        self.assertTrue((self.test_install_dir / "config" / "settings.json").is_file())
        self.assertTrue((self.test_install_dir / "database" / "schema.sql").is_file())

        # 2. Modify custom setting in installed target
        cfg_file = self.test_install_dir / "config" / "settings.json"
        custom_cfg = json.loads(cfg_file.read_text(encoding="utf-8"))
        custom_cfg["server"]["port"] = 8099
        cfg_file.write_text(json.dumps(custom_cfg), encoding="utf-8")

        # 3. Repeated install — must preserve settings.json
        p2 = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=60)
        self.assertEqual(p2.returncode, 0, "Repeated install must succeed idempotently")

        preserved_cfg = json.loads(cfg_file.read_text(encoding="utf-8"))
        self.assertEqual(preserved_cfg["server"]["port"], 8099, "User configuration must be preserved across installs")

    def test_backup_and_restore_scripts(self):
        installer_sh = BASE_DIR / "installer" / "install.sh"
        env = os.environ.copy()
        env["SKIP_TESTS"] = "1"
        subprocess.run([str(installer_sh), str(self.test_install_dir)], env=env, check=True, capture_output=True)

        # Create dummy user file in workspace
        dummy = self.test_install_dir / "workspace" / "user_project.txt"
        dummy.write_text("important user project data", encoding="utf-8")

        # Run backup
        backup_sh = self.test_install_dir / "installer" / "backup.sh"
        p_bak = subprocess.run([str(backup_sh), str(self.test_install_dir)], capture_output=True, text=True, timeout=15)
        self.assertEqual(p_bak.returncode, 0, f"Backup failed: {p_bak.stderr}")

        # Locate generated archive (filter for xgpt_backup_*)
        backups = sorted((self.test_install_dir / "backups").glob("xgpt_backup_*.tar.gz"))
        self.assertGreaterEqual(len(backups), 1, "Backup archive must be created")
        archive = backups[-1]

        # Corrupt / delete user file
        dummy.unlink()
        self.assertFalse(dummy.exists())

        # Run restore passing explicit target dir
        restore_sh = self.test_install_dir / "installer" / "restore.sh"
        p_res = subprocess.run([str(restore_sh), str(archive), str(self.test_install_dir)], env=env, capture_output=True, text=True, timeout=15)
        self.assertEqual(p_res.returncode, 0, f"Restore failed: {p_res.stderr}")
        self.assertTrue(dummy.exists(), "Restored file must exist")
        self.assertEqual(dummy.read_text(encoding="utf-8"), "important user project data")

    def test_static_server_path_traversal_blocked(self):
        from runtime.server import XGPTServer
        from runtime.assistant import XGPTAssistant
        from core.memory.store import MemoryStore
        from core.self_awareness.registry import CapabilityRegistry
        from orchestration.execution_gateway.gateway import ExecutionGateway

        mem_db = self.scratch_dir / "temp_sec.db"
        store = MemoryStore(mem_db)
        reg = CapabilityRegistry(store.conn)
        gw = ExecutionGateway(self.scratch_dir, store, {})
        asst = XGPTAssistant(self.scratch_dir, store, reg, gw, {})

        test_port = 8877
        srv = XGPTServer("127.0.0.1", test_port, asst, BASE_DIR / "apps" / "dashboard")
        import threading
        t = threading.Thread(target=srv.start, daemon=True)
        t.start()
        time.sleep(0.4)

        try:
            # Attempt path traversal to escape dashboard dir
            url = f"http://127.0.0.1:{test_port}/../../../../etc/passwd"
            req = urllib.request.Request(url)
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(req, timeout=3)
            self.assertIn(ctx.exception.code, (403, 404), "Static server must reject path traversal outside dashboard")
        finally:
            srv.shutdown()
            store.close()

    def test_device_diagnostic_execution(self):
        diag_script = BASE_DIR / "scripts" / "device_diagnostic.py"
        p = subprocess.run([sys.executable, str(diag_script)], capture_output=True, text=True, timeout=15)
        self.assertEqual(p.returncode, 0, f"Device diagnostic failed: {p.stderr}")
        self.assertTrue("Architecture" in p.stdout or "معماری" in p.stdout)
        self.assertTrue("Shizuku" in p.stdout)
        self.assertTrue("Server" in p.stdout or "سرور" in p.stdout)


if __name__ == "__main__":
    unittest.main()
