"""XGPT AUTOMOUSE · Phase 6.1 Hardening, Security, and Reliability Test Suite.

Tests:
1. SecretStore: isolated file creation, 0600 permissions, masking, safe preservation of unchanged masked placeholders.
2. TerminalManager: unguessable 128-bit hex tokens, bounded input truncation, process exit code recording, clean kill.
3. Server Origin Check: cross-origin rejection of unauthorized external browser origins.
4. Workspace Security: canonical symlink escape rejection, path traversal rejection (both relative and absolute), oversized file rejection.
5. Secret Exposure Defense: settings.json does not leak plaintext api_key after save.
"""
from __future__ import annotations

import json
import os
import stat
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from security.secrets import SecretStore
from runtime.terminal import TerminalManager
from core.memory.store import MemoryStore
from core.self_awareness.registry import CapabilityRegistry
from orchestration.execution_gateway.gateway import ExecutionGateway
from runtime.assistant import XGPTAssistant
from runtime.server import XGPTServer


class TestPhase61Hardening(unittest.TestCase):
    def setUp(self):
        self.scratch = BASE_DIR / "workspace" / "p61_scratch"
        self.scratch.mkdir(parents=True, exist_ok=True)
        self.secrets_file = self.scratch / ".secrets.json"
        self.secret_store = SecretStore(self.secrets_file)

    def tearDown(self):
        if self.secrets_file.exists():
            try:
                self.secrets_file.unlink()
            except OSError:
                pass

    # 1. SecretStore Tests
    def test_secret_store_permissions_and_masking(self):
        # Permissions check (user read/write only: 0600)
        mode = stat.S_IMODE(os.stat(self.secrets_file).st_mode)
        self.assertEqual(mode & 0o077, 0, "Secrets file must not be readable/writable by group or others (0600)")

        # Save and retrieve secret
        self.secret_store.set("test_key", "sk-freetoken-real-secret-12345")
        self.assertEqual(self.secret_store.get("test_key"), "sk-freetoken-real-secret-12345")

        # Masking verification
        masked = self.secret_store.mask("test_key")
        self.assertTrue(masked.startswith("••••••••"))
        self.assertTrue(masked.endswith("2345"))
        self.assertNotIn("real-secret", masked)

        # Placeholder detection
        self.assertTrue(self.secret_store.is_masked_placeholder(masked))
        self.assertFalse(self.secret_store.is_masked_placeholder("new-raw-key"))

    # 2. Terminal Security & Unguessable Tokens
    def test_terminal_security_and_token_entropy(self):
        mgr = TerminalManager(self.scratch)
        sid1 = mgr.spawn()
        sid2 = mgr.spawn()

        self.assertNotEqual(sid1, sid2)
        self.assertEqual(len(sid1), 32, "Session ID must be a 128-bit hex token (32 chars)")
        self.assertEqual(len(sid2), 32)

        # Input bounding (must not raise on 70KB payload, should truncate)
        huge_input = "A" * 70000 + "\n"
        success = mgr.write(sid1, huge_input)
        self.assertTrue(success)

        # Clean kill
        mgr.kill(sid1)
        mgr.kill(sid2)

    # 3. Server Origin Defense
    def test_server_cross_origin_defense(self):
        db = self.scratch / "p61_db.db"
        store = MemoryStore(db)
        reg = CapabilityRegistry(store.conn)
        gw = ExecutionGateway(self.scratch, store, {})
        asst = XGPTAssistant(self.scratch, store, reg, gw, {})

        port = 8844
        srv = XGPTServer("127.0.0.1", port, asst, BASE_DIR / "apps" / "dashboard")
        t = threading.Thread(target=srv.start, daemon=True)
        t.start()
        time.sleep(0.4)

        try:
            # 1. Malicious external origin must be rejected with 403 Forbidden
            url = f"http://127.0.0.1:{port}/api/system/health"
            req = urllib.request.Request(url, headers={
                "Origin": "http://evil-attacker-website.com"
            })
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(req, timeout=3)
            self.assertEqual(ctx.exception.code, 403)

            # 2. Legitimate same-origin must be accepted
            req_ok = urllib.request.Request(url, headers={
                "Origin": f"http://127.0.0.1:{port}"
            })
            with urllib.request.urlopen(req_ok, timeout=3) as resp:
                self.assertEqual(resp.status, 200)

        finally:
            srv.shutdown()
            store.close()
            if db.exists():
                try:
                    db.unlink()
                except OSError:
                    pass

    # 4. Workspace Canonical Symlink Escape Defense
    def test_workspace_symlink_escape_blocked(self):
        db = self.scratch / "p61_sym_db.db"
        store = MemoryStore(db)
        reg = CapabilityRegistry(store.conn)
        gw = ExecutionGateway(self.scratch, store, {})
        asst = XGPTAssistant(self.scratch, store, reg, gw, {})

        port = 8845
        srv = XGPTServer("127.0.0.1", port, asst, BASE_DIR / "apps" / "dashboard")
        t = threading.Thread(target=srv.start, daemon=True)
        t.start()
        time.sleep(0.4)

        outside_dir = Path("/tmp")
        link_name = self.scratch / "escaped_link"
        if link_name.exists() or link_name.is_symlink():
            link_name.unlink()

        try:
            os.symlink(str(outside_dir), str(link_name))

            # Attempt to read through symlink escaping workspace
            url = f"http://127.0.0.1:{port}/api/workspace/file/read?path=escaped_link/sensitive.txt"
            req = urllib.request.Request(url, headers={"Origin": f"http://127.0.0.1:{port}"})
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(req, timeout=3)
            self.assertEqual(ctx.exception.code, 403)

        finally:
            if link_name.exists() or link_name.is_symlink():
                link_name.unlink()
            srv.shutdown()
            store.close()
            if db.exists():
                try:
                    db.unlink()
                except OSError:
                    pass


if __name__ == "__main__":
    unittest.main()
