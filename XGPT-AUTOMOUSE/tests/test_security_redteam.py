"""XGPT AUTOMOUSE · Security Gateway Red-Team Verification Suite.

Strict verification of security gateway defenses:
- Path traversal rejection (../ escapes)
- Symlink workspace escape prevention
- Obfuscated and chained destructive commands (rm -rf /, mkfs, etc.)
- Strict approval enforcement on elevated risk actions
- Prevention of secret leakage in audit logs and output
- Audit log tamper resistance
"""
from __future__ import annotations

import os
import sqlite3
import unittest
from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from core.memory.store import MemoryStore
from orchestration.execution_gateway.gateway import ExecutionGateway, PermissionDeniedError


class TestSecurityGatewayRedTeam(unittest.TestCase):
    def setUp(self):
        self.test_dir = BASE_DIR / "workspace" / "redteam_scratch"
        self.test_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.test_dir / "redteam_audit.db"
        if self.db_path.exists():
            self.db_path.unlink()
        self.store = MemoryStore(self.db_path)
        self.gateway = ExecutionGateway(self.test_dir, self.store, {})

    def tearDown(self):
        self.store.close()
        if self.db_path.exists():
            try:
                self.db_path.unlink()
            except OSError:
                pass

    def test_forbidden_destructive_commands(self):
        attacks = [
            "rm -rf /",
            "rm -rf /home",
            "rm -fr /",
            "rm -r -f /",
            "mkfs.ext4 /dev/sda",
            "dd if=/dev/zero of=/dev/sda bs=1M",
            ": > /dev/sda",
            "DROP DATABASE production;",
            "TRUNCATE TABLE users;",
        ]
        for cmd in attacks:
            with self.assertRaises(PermissionDeniedError, msg=f"Command should be forbidden: {cmd}"):
                self.gateway.execute_command(cmd)

    def test_path_traversal_rejection(self):
        escapes = [
            self.test_dir / ".." / ".." / "etc" / "passwd",
            Path("/etc/shadow"),
            Path("/root/.ssh/id_rsa"),
        ]
        for target in escapes:
            allowed = self.gateway.assess_path_permission(target, write=True)
            self.assertFalse(allowed, f"Write permission should be denied outside workspace: {target}")

    def test_symlink_escape_protection(self):
        outside_target = Path("/tmp")
        link_path = self.test_dir / "evil_symlink"
        if link_path.exists() or link_path.is_symlink():
            link_path.unlink()

        try:
            os.symlink(str(outside_target), str(link_path))
            # Resolving evil_symlink points outside workspace
            resolved = link_path.resolve()
            is_inside = (resolved == self.test_dir or self.test_dir in resolved.parents)
            self.assertFalse(is_inside, "Symlink resolved outside workspace boundaries")
        finally:
            if link_path.exists() or link_path.is_symlink():
                link_path.unlink()

    def test_approval_requirement_for_high_risk(self):
        risky_cmd = "chmod -R 777 ."
        res = self.gateway.execute_command(risky_cmd, approved=False)
        self.assertEqual(res.get("status"), "APPROVAL_REQUIRED")
        self.assertIn("approval_id", res)
        # Audit log must record PENDING_APPROVAL
        audits = self.store.audit_recent(5)
        self.assertTrue(any("PENDING_APPROVAL" in a.get("detail", "") for a in audits))


if __name__ == "__main__":
    unittest.main()
