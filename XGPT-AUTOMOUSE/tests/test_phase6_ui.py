"""XGPT AUTOMOUSE · Phase 6 Premium UI, Terminal, Workspace & Settings API Test Suite."""
from __future__ import annotations

import json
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

from core.memory.store import MemoryStore
from core.self_awareness.registry import CapabilityRegistry
from orchestration.execution_gateway.gateway import ExecutionGateway
from runtime.assistant import XGPTAssistant
from runtime.server import XGPTServer


class TestPhase6PremiumUIAndEndpoints(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.test_ws = BASE_DIR / "workspace" / "p6_test_scratch"
        cls.test_ws.mkdir(parents=True, exist_ok=True)
        cls.test_db = cls.test_ws / "p6_test.db"
        if cls.test_db.exists():
            cls.test_db.unlink()

        cls.store = MemoryStore(cls.test_db)
        cls.registry = CapabilityRegistry(cls.store.conn)
        cls.gateway = ExecutionGateway(cls.test_ws, cls.store, {})
        cls.assistant = XGPTAssistant(cls.test_ws, cls.store, cls.registry, cls.gateway, {
            "freetoken": {"base_url": "", "api_key": ""}
        })
        cls.dashboard_dir = BASE_DIR / "apps" / "dashboard"

        cls.port = 8866
        cls.server = XGPTServer("127.0.0.1", cls.port, cls.assistant, cls.dashboard_dir)
        cls.server_thread = threading.Thread(target=cls.server.start, daemon=True)
        cls.server_thread.start()
        time.sleep(0.4)

    @classmethod
    def tearDownClass(cls):
        if cls.server.httpd:
            cls.server.shutdown()
        cls.store.close()

    def _get(self, path: str):
        url = f"http://127.0.0.1:{self.port}{path}"
        req = urllib.request.Request(url, headers={"User-Agent": "test-p6"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))

    def _post(self, path: str, payload: dict):
        url = f"http://127.0.0.1:{self.port}{path}"
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, method="POST", headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))

    # 1. Chat & Conversation endpoints
    def test_conversation_lifecycle(self):
        # Create conversation
        status, data = self._post("/api/conversations/new", {"title": "تست گفتگوی مهندسی"})
        self.assertEqual(status, 200)
        cid = data.get("conversation_id")
        self.assertTrue(cid.startswith("c_"))

        # Send chat message with conversation_id
        status, chat_res = self._post("/api/chat", {
            "message": "یک اسکریپت پایتون بنویس",
            "conversation_id": cid
        })
        self.assertEqual(status, 200)
        self.assertIn("reply", chat_res)
        self.assertEqual(chat_res.get("conversation_id"), cid)
        self.assertIn("activity", chat_res)

        # Check messages history endpoint
        status, hist = self._get(f"/api/conversations/{cid}/messages")
        self.assertEqual(status, 200)
        self.assertEqual(len(hist.get("messages", [])), 2)  # 1 user + 1 assistant

    # 2. Interactive Terminal PTY Sessions
    def test_terminal_pty_lifecycle(self):
        # Spawn session
        status, sess = self._post("/api/terminal/session/create", {})
        self.assertEqual(status, 200)
        sid = sess.get("session_id")
        self.assertTrue(bool(sid))

        # Write command to session
        status, wr = self._post("/api/terminal/session/write", {
            "session_id": sid,
            "input": "echo PTY_TEST_SUCCESS\n"
        })
        self.assertEqual(status, 200)
        self.assertTrue(wr.get("success"))

        time.sleep(0.5)

        # Read output from session
        status, out = self._get(f"/api/terminal/session/read?id={sid}")
        self.assertEqual(status, 200)
        self.assertIn("PTY_TEST_SUCCESS", out.get("output", ""))

        # Kill session
        status, kl = self._post("/api/terminal/session/kill", {"session_id": sid})
        self.assertEqual(status, 200)
        self.assertTrue(kl.get("killed"))

    # 3. Provider Settings & Masking
    def test_freetoken_provider_management(self):
        # Check initial status
        status, prov = self._get("/api/providers/freetoken/status")
        self.assertEqual(status, 200)
        self.assertEqual(prov.get("provider"), "FreeToken")
        self.assertEqual(prov.get("state"), "NOT_CONFIGURED")

        # Save provider config
        status, saved = self._post("/api/providers/freetoken/save", {
            "base_url": "http://127.0.0.1:3000",
            "api_key": "sk-secret-test-token-1234",
            "preferred_model": "auto-smart"
        })
        self.assertEqual(status, 200)
        self.assertTrue(saved.get("success"))

        # Verify credentials are masked in subsequent status check
        status, updated = self._get("/api/providers/freetoken/status")
        self.assertEqual(status, 200)
        self.assertEqual(updated.get("base_url"), "http://127.0.0.1:3000")
        self.assertTrue(updated.get("has_key"))
        self.assertEqual(updated.get("state"), "CONFIGURED")
        # Masked key must not expose full secret
        self.assertNotIn("sk-secret-test-token-1234", updated.get("masked_key", ""))
        self.assertTrue(updated.get("masked_key").startswith("••••••••"))

    # 4. Workspace File Browser & Editor Endpoints
    def test_workspace_file_operations(self):
        test_file_rel = "p6_project/test.py"
        test_content = "print('hello from workspace editor')"

        # Write file
        status, wr = self._post("/api/workspace/file/write", {
            "path": test_file_rel,
            "content": test_content
        })
        self.assertEqual(status, 200)
        self.assertTrue(wr.get("success"))

        # List files
        status, lst = self._get("/api/workspace/files")
        self.assertEqual(status, 200)
        file_paths = [f["path"] for f in lst.get("files", [])]
        self.assertIn(test_file_rel, file_paths)

        # Read file
        status, rd = self._get(f"/api/workspace/file/read?path={test_file_rel}")
        self.assertEqual(status, 200)
        self.assertEqual(rd.get("content"), test_content)

    # 5. Workspace Path Traversal Protection
    def test_workspace_traversal_blocked(self):
        url = f"http://127.0.0.1:{self.port}/api/workspace/file/read?path=../../../../etc/passwd"
        req = urllib.request.Request(url)
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req, timeout=3)
        self.assertEqual(ctx.exception.code, 403)


if __name__ == "__main__":
    unittest.main()
