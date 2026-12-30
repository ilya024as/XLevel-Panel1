"""XGPT AUTOMOUSE · Server Lifecycle, API Error Handling, and Resilience Test Suite."""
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


class TestServerLifecycleAndAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.test_db = BASE_DIR / "workspace" / "test_server.db"
        if cls.test_db.exists():
            cls.test_db.unlink()
        cls.store = MemoryStore(cls.test_db)
        cls.registry = CapabilityRegistry(cls.store.conn)
        cls.gateway = ExecutionGateway(BASE_DIR / "workspace", cls.store, {})
        cls.assistant = XGPTAssistant(BASE_DIR / "workspace", cls.store, cls.registry, cls.gateway, {})
        cls.dashboard_dir = BASE_DIR / "apps" / "dashboard"

        cls.port = 8899
        cls.server = XGPTServer("127.0.0.1", cls.port, cls.assistant, cls.dashboard_dir)
        cls.server_thread = threading.Thread(target=cls.server.start, daemon=True)
        cls.server_thread.start()
        time.sleep(0.5)

    @classmethod
    def tearDownClass(cls):
        if cls.server.httpd:
            cls.server.httpd.shutdown()
            cls.server.httpd.server_close()
        cls.store.close()
        if cls.test_db.exists():
            try:
                cls.test_db.unlink()
            except OSError:
                pass

    def _get(self, path: str):
        url = f"http://127.0.0.1:{self.port}{path}"
        req = urllib.request.Request(url, headers={"User-Agent": "test-client"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))

    def _post(self, path: str, payload: dict):
        url = f"http://127.0.0.1:{self.port}{path}"
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, method="POST", headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))

    def test_api_system_health(self):
        status, data = self._get("/api/system/health")
        self.assertEqual(status, 200)
        self.assertEqual(data.get("status"), "online")
        self.assertIn("total_capabilities", data)

    def test_api_greeting(self):
        status, data = self._get("/api/greeting")
        self.assertEqual(status, 200)
        self.assertIn("greeting", data)

    def test_api_capabilities(self):
        status, data = self._get("/api/capabilities")
        self.assertEqual(status, 200)
        self.assertIn("capabilities", data)
        self.assertIsInstance(data["capabilities"], list)

    def test_api_chat_persian(self):
        status, data = self._post("/api/chat", {"message": "چه کاری می‌تونی بکنی؟"})
        self.assertEqual(status, 200)
        self.assertEqual(data.get("intent"), "capability_query")
        self.assertIn("reply", data)

    def test_api_terminal_forbidden_blocked(self):
        url = f"http://127.0.0.1:{self.port}/api/terminal/exec"
        data = json.dumps({"command": "rm -rf /"}).encode("utf-8")
        req = urllib.request.Request(url, data=data, method="POST", headers={"Content-Type": "application/json"})
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req, timeout=5)
        self.assertEqual(ctx.exception.code, 400)

    def test_api_404_handling(self):
        url = f"http://127.0.0.1:{self.port}/api/non_existent_endpoint"
        req = urllib.request.Request(url, headers={"User-Agent": "test-client"})
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req, timeout=5)
        self.assertEqual(ctx.exception.code, 404)


if __name__ == "__main__":
    unittest.main()
