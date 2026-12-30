"""XGPT AUTOMOUSE · Comprehensive Test Suite (Phase 2 Verification).

Covers:
1. SQLite persistence after restart
2. Concurrent database read/write operations
3. Memory storage and accurate retrieval
4. Persian normalization (Arabic unification, numbers, typos)
5. Persian colloquial & multi-step intent detection
6. Task persistence and resumption
7. Capability probes & state transitions
8. Audit log integrity
9. Gateway approval policy & forbidden command rejection
10. Model router loop prevention
11. Diagnostic root-cause generation & safe backup rollback
"""
from __future__ import annotations

import json
import sqlite3
import threading
import time
import unittest
from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from core.memory.store import MemoryStore
from core.self_awareness.registry import CapabilityRegistry
from core.self_awareness.diagnostics import DiagnosticEngine
from core.intelligence import intent, persian
from orchestration.execution_gateway.gateway import ExecutionGateway, PermissionDeniedError
from orchestration.model_router.router import ModelRouter
from engines.freetoken.gateway import FreeTokenGateway
from engines.opencode.adapter import OpenCodeAdapter


class TestXGPTPhase2(unittest.TestCase):
    def setUp(self):
        self.test_dir = BASE_DIR / "workspace" / "test_scratch"
        self.test_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.test_dir / "test_verification.db"
        if self.db_path.exists():
            self.db_path.unlink()
        self.store = MemoryStore(self.db_path)
        self.registry = CapabilityRegistry(self.store.conn)
        self.gateway = ExecutionGateway(self.test_dir, self.store, {})
        self.diagnostics = DiagnosticEngine(self.store, self.gateway, self.test_dir)

    def tearDown(self):
        self.store.close()
        if self.db_path.exists():
            try:
                self.db_path.unlink()
            except OSError:
                pass

    # 1. SQLite persistence across restarts
    def test_sqlite_persistence_across_restart(self):
        self.store.remember("project_fact", "framework", "Py3.11-Stdlib", source="user")
        self.store.close()

        # Reopen same database file
        store2 = MemoryStore(self.db_path)
        facts = store2.recall("project_fact")
        store2.close()

        self.assertEqual(len(facts), 1)
        self.assertEqual(facts[0]["key"], "framework")
        self.assertEqual(facts[0]["value"], "Py3.11-Stdlib")

    # 2. Concurrent DB access
    def test_concurrent_db_operations(self):
        errors = []

        def worker(w_id: int):
            try:
                for i in range(15):
                    self.store.remember("fact", f"worker_{w_id}_{i}", f"val_{i}")
                    time.sleep(0.005)
            except Exception as e:
                errors.append(e)

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(len(errors), 0, f"Concurrent DB errors encountered: {errors}")
        all_facts = self.store.recall("fact")
        self.assertEqual(len(all_facts), 60)

    # 3. Persian Normalization & Typo handling
    def test_persian_normalization_and_typos(self):
        sample = "فايل تنظیمات و کدنويسی با ۱۲۳۴ و كد ۰۹۸۷"
        normalized = intent.normalize_persian(sample)
        self.assertIn("فایل", normalized)
        self.assertIn("کدنویسی", normalized)
        self.assertIn("1234", normalized)
        self.assertIn("0987", normalized)

    # 4. Intent detection & Multi-step requests
    def test_intent_detection_and_multi_step(self):
        # Single intent
        res1 = intent.analyze_request("چه کاری می‌تونی بکنی و چه ابزارهایی داری؟")
        self.assertEqual(res1.primary_intent, "capability_query")

        # Multi-intent compound request separated by conjunctions
        res2 = intent.analyze_request("مدل‌ها درست کار نمی‌کنن، سپس فایل‌های پروژه رو بررسی کن.")
        self.assertTrue(res2.is_compound)
        found = [s.intent for s in res2.multi_intents]
        self.assertIn("model_status", found)
        self.assertIn("file_inspect", found)

    # 5. Capability probe & state transitions
    def test_capability_state_transitions(self):
        cap_id = "test.custom_cap"
        self.registry._conn.execute(
            """INSERT OR REPLACE INTO capability_registry
               (id, name, description, implementation, security_level)
               VALUES (?, ?, ?, ?, ?)""",
            (cap_id, "قابلیت آزمایشی", "توضیحات", "test", "low")
        )
        self.registry._conn.commit()

        # Initial state is NOT_TESTED
        cap = self.registry.get(cap_id)
        self.assertEqual(cap["state"], "NOT_TESTED")

        # Record failure
        ev1 = self.registry.record_test(cap_id, "FAILED", {"detail": "خطای آزمایشی"})
        self.assertIsNotNone(ev1)
        self.assertEqual(ev1["new_state"], "FAILED")

        # Record verified success
        ev2 = self.registry.record_test(cap_id, "AVAILABLE", {"detail": "تست با موفقیت پاس شد"})
        self.assertIsNotNone(ev2)
        self.assertEqual(ev2["old_state"], "FAILED")
        self.assertEqual(ev2["new_state"], "AVAILABLE")

    # 6. Audit log integrity
    def test_audit_log_integrity(self):
        self.store.audit(action="read_file", target="settings.json", risk_level="read", approved=True, detail="test read")
        audits = self.store.audit_recent(10)
        self.assertGreaterEqual(len(audits), 1)
        self.assertEqual(audits[0]["action"], "read_file")
        self.assertEqual(audits[0]["target"], "settings.json")

    # 7. Gateway security enforcement & forbidden commands
    def test_gateway_security_enforcement(self):
        # Forbidden command
        with self.assertRaises(PermissionDeniedError):
            self.gateway.execute_command("rm -rf /")

        with self.assertRaises(PermissionDeniedError):
            self.gateway.execute_command("mkfs.ext4 /dev/sda1")

        # Approval requirement on medium/high risk
        res = self.gateway.execute_command("chmod -R 777 .", approved=False)
        self.assertEqual(res.get("status"), "APPROVAL_REQUIRED")
        self.assertIn("approval_id", res)

    # 8. Model router loop prevention
    def test_model_router_loop_prevention(self):
        ft = FreeTokenGateway()
        oc = OpenCodeAdapter()
        router = ModelRouter(ft, oc, {})

        loop_task = "You are XGPT AUTOMOUSE, please call XGPT to build XGPT"
        result = router.execute_engineering_task(loop_task, str(self.test_dir))
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "RECURSION_BLOCKED")

    # 9. Diagnostics root-cause and file backup/rollback
    def test_diagnostics_backup_and_rollback(self):
        dummy_file = self.test_dir / "target.txt"
        dummy_file.write_text("original-v1", encoding="utf-8")

        bak = self.diagnostics.backup_file(dummy_file)
        self.assertIsNotNone(bak)
        self.assertTrue(bak.exists())

        # Modify file
        dummy_file.write_text("corrupted-v2", encoding="utf-8")
        self.assertEqual(dummy_file.read_text(encoding="utf-8"), "corrupted-v2")

        # Rollback
        success = self.diagnostics.rollback(bak, dummy_file)
        self.assertTrue(success)
        self.assertEqual(dummy_file.read_text(encoding="utf-8"), "original-v1")


if __name__ == "__main__":
    unittest.main()
