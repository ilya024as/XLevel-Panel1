"""Tests for XGPT AUTOMOUSE Core Intelligence, Capability Engine, and Gateway."""
import json
import sqlite3
import unittest
from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from core.memory.store import MemoryStore
from core.self_awareness.registry import CapabilityRegistry
from core.intelligence import intent, persian
from orchestration.execution_gateway.gateway import ExecutionGateway


class TestXGPTCore(unittest.TestCase):
    def setUp(self):
        self.db_path = BASE_DIR / "database" / "test_xgpt.db"
        if self.db_path.exists():
            self.db_path.unlink()
        self.store = MemoryStore(self.db_path)
        self.registry = CapabilityRegistry(self.store.conn)
        self.gateway = ExecutionGateway(BASE_DIR / "workspace", self.store, {})

    def tearDown(self):
        self.store.conn.close()
        if self.db_path.exists():
            self.db_path.unlink()

    def test_persian_normalization(self):
        raw = "يک تست كوتاه با ۰۱۲۳۴"
        norm = persian.normalize(raw)
        self.assertEqual(norm, "یک تست کوتاه با 01234")

    def test_intent_detection(self):
        res = intent.detect("چه کارهایی می‌تونی بکنی؟")
        self.assertEqual(res.primary_intent, "capability_query")

        res2 = intent.detect("مدل‌ها کار نمی‌کنن، مشکل کجاست؟")
        self.assertIn(res2.primary_intent, ("model_status", "diagnose"))

    def test_capability_registry_seeding(self):
        caps = self.registry.all()
        self.assertGreater(len(caps), 5)
        ids = [c["id"] for c in caps]
        self.assertIn("shell.execution", ids)
        self.assertIn("freetoken.gateway", ids)

    def test_gateway_forbidden_command(self):
        with self.assertRaises(Exception):
            self.gateway.execute_command("rm -rf /")

    def test_gateway_safe_command(self):
        res = self.gateway.execute_command("echo hello_xgpt")
        self.assertEqual(res.get("status"), "SUCCESS")
        self.assertIn("hello_xgpt", res.get("stdout", ""))


if __name__ == "__main__":
    unittest.main()
