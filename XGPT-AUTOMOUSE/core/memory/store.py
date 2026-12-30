"""XGPT AUTOMOUSE · Persistent memory store (SQLite, stdlib only).

Single authoritative implementation for project memory: facts, decisions,
conversations, messages, task records, diagnostics, approvals, audit log.
"""
from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from pathlib import Path

SCHEMA_VERSION = 1


class MemoryStore:
    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    @property
    def conn(self) -> sqlite3.Connection:
        return self._conn

    # ------------------------------------------------------------------ setup
    def _init_schema(self) -> None:
        schema_file = Path(__file__).resolve().parents[2] / "database" / "schema.sql"
        with self._lock:
            if schema_file.exists():
                self._conn.executescript(schema_file.read_text(encoding="utf-8"))
            cur = self._conn.execute("SELECT version FROM schema_version ORDER BY version DESC LIMIT 1")
            row = cur.fetchone()
            if row is None:
                self._conn.execute("INSERT INTO schema_version(version) VALUES (?)", (SCHEMA_VERSION,))
            self._conn.commit()

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    # ------------------------------------------------------------------ facts
    def remember(self, kind: str, key: str, value: str, source: str = "assistant") -> None:
        with self._lock:
            self._conn.execute(
                """INSERT INTO memory_facts(kind, key, value, source)
                   VALUES (?, ?, ?, ?)
                   ON CONFLICT(kind, key) DO UPDATE SET
                       value = excluded.value, source = excluded.source,
                       updated_at = datetime('now')""",
                (kind, key, value, source),
            )
            self._conn.commit()

    def recall(self, kind: str | None = None) -> list[dict]:
        q = "SELECT kind, key, value, source, updated_at FROM memory_facts"
        args: tuple = ()
        if kind:
            q += " WHERE kind = ?"
            args = (kind,)
        q += " ORDER BY updated_at DESC"
        with self._lock:
            rows = self._conn.execute(q, args).fetchall()
        return [dict(r) for r in rows]

    def forget(self, kind: str, key: str) -> bool:
        with self._lock:
            cur = self._conn.execute(
                "DELETE FROM memory_facts WHERE kind = ? AND key = ?", (kind, key)
            )
            self._conn.commit()
            return cur.rowcount > 0

    # ----------------------------------------------------------- conversations
    def new_conversation(self, title: str = "") -> str:
        cid = "c_" + uuid.uuid4().hex[:12]
        with self._lock:
            self._conn.execute(
                "INSERT INTO conversations(id, title) VALUES (?, ?)", (cid, title)
            )
            self._conn.commit()
        return cid

    def add_message(self, conversation_id: str, role: str, content: str,
                    intent: str | None = None) -> int:
        with self._lock:
            cur = self._conn.execute(
                "INSERT INTO messages(conversation_id, role, content, intent) VALUES (?, ?, ?, ?)",
                (conversation_id, role, content, intent),
            )
            self._conn.execute(
                "UPDATE conversations SET updated_at = datetime('now') WHERE id = ?",
                (conversation_id,),
            )
            self._conn.commit()
            return int(cur.lastrowid)

    def history(self, conversation_id: str, limit: int = 40) -> list[dict]:
        with self._lock:
            rows = self._conn.execute(
                """SELECT role, content, intent, created_at FROM messages
                   WHERE conversation_id = ? ORDER BY id DESC LIMIT ?""",
                (conversation_id, limit),
            ).fetchall()
        return [dict(r) for r in reversed(rows)]

    def list_conversations(self, limit: int = 30) -> list[dict]:
        with self._lock:
            rows = self._conn.execute(
                """SELECT c.id, c.title, c.updated_at,
                          (SELECT COUNT(*) FROM messages m WHERE m.conversation_id = c.id) AS n
                   FROM conversations c ORDER BY c.updated_at DESC LIMIT ?""",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    # ------------------------------------------------------------------- tasks
    def create_task(self, original_request: str, intent: str,
                    plan: list[dict], conversation_id: str | None = None) -> str:
        tid = "t_" + uuid.uuid4().hex[:12]
        with self._lock:
            self._conn.execute(
                """INSERT INTO tasks(id, conversation_id, original_request, intent, plan_json)
                   VALUES (?, ?, ?, ?, ?)""",
                (tid, conversation_id, original_request, intent, json.dumps(plan, ensure_ascii=False)),
            )
            self._conn.commit()
        return tid

    def update_task(self, task_id: str, status: str | None = None,
                    result: str | None = None, plan: list[dict] | None = None) -> None:
        sets, args = [], []
        if status is not None:
            sets.append("status = ?")
            args.append(status)
        if result is not None:
            sets.append("result = ?")
            args.append(result)
        if plan is not None:
            sets.append("plan_json = ?")
            args.append(json.dumps(plan, ensure_ascii=False))
        if not sets:
            return
        sets.append("updated_at = datetime('now')")
        args.append(task_id)
        with self._lock:
            self._conn.execute(f"UPDATE tasks SET {', '.join(sets)} WHERE id = ?", tuple(args))
            self._conn.commit()

    def get_task(self, task_id: str) -> dict | None:
        with self._lock:
            row = self._conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        if row is None:
            return None
        d = dict(row)
        d["plan"] = json.loads(d.pop("plan_json") or "[]")
        return d

    def list_tasks(self, limit: int = 30) -> list[dict]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM tasks ORDER BY updated_at DESC LIMIT ?", (limit,)
            ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["plan"] = json.loads(d.pop("plan_json") or "[]")
            out.append(d)
        return out

    # ------------------------------------------------------------- diagnostics
    def create_diagnostic(self, component: str, symptom: str, evidence: dict,
                          hypothesis: str, confidence: float, affected: list[str],
                          proposed_fix: str, risk: str, approval_required: bool,
                          test_plan: str) -> str:
        did = "d_" + uuid.uuid4().hex[:12]
        with self._lock:
            self._conn.execute(
                """INSERT INTO diagnostics(id, component, symptom, evidence_json, hypothesis,
                   confidence, affected_json, proposed_fix, risk, approval_required, test_plan)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (did, component, symptom, json.dumps(evidence, ensure_ascii=False), hypothesis,
                 confidence, json.dumps(affected, ensure_ascii=False), proposed_fix, risk,
                 int(approval_required), test_plan),
            )
            self._conn.commit()
        return did

    def resolve_diagnostic(self, diagnostic_id: str, result: str) -> None:
        with self._lock:
            self._conn.execute(
                "UPDATE diagnostics SET result = ? WHERE id = ?", (result, diagnostic_id)
            )
            self._conn.commit()

    # --------------------------------------------------------------- approvals
    def create_approval(self, action: str, target: str, risk_level: str,
                        task_id: str | None = None) -> str:
        aid = "a_" + uuid.uuid4().hex[:12]
        with self._lock:
            self._conn.execute(
                """INSERT INTO approvals(id, task_id, action, target, risk_level)
                   VALUES (?, ?, ?, ?, ?)""",
                (aid, task_id, action, target, risk_level),
            )
            self._conn.commit()
        return aid

    def decide_approval(self, approval_id: str, approved: bool) -> bool:
        with self._lock:
            cur = self._conn.execute(
                """UPDATE approvals SET status = ?, decided_at = datetime('now')
                   WHERE id = ? AND status = 'pending'""",
                ("approved" if approved else "rejected", approval_id),
            )
            self._conn.commit()
            return cur.rowcount > 0

    def pending_approvals(self) -> list[dict]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM approvals WHERE status = 'pending' ORDER BY created_at"
            ).fetchall()
        return [dict(r) for r in rows]

    # ------------------------------------------------------------------- audit
    def audit(self, action: str, target: str = "", risk_level: str = "read",
              approved: bool = False, detail: str = "", actor: str = "assistant") -> None:
        with self._lock:
            self._conn.execute(
                """INSERT INTO audit_log(actor, action, target, risk_level, approved, detail)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (actor, action, target, risk_level, int(approved), detail),
            )
            self._conn.commit()

    def audit_recent(self, limit: int = 50) -> list[dict]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(r) for r in rows]

    # ------------------------------------------------------------- model stats
    def record_model_stat(self, model: str, provider: str, latency_ms: float | None,
                          success: bool, error: str = "") -> None:
        with self._lock:
            self._conn.execute(
                "INSERT INTO model_stats(model, provider, latency_ms, success, error) VALUES (?, ?, ?, ?, ?)",
                (model, provider, latency_ms, int(success), error),
            )
            self._conn.commit()

    def model_stats(self, model: str, limit: int = 20) -> list[dict]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM model_stats WHERE model = ? ORDER BY id DESC LIMIT ?",
                (model, limit),
            ).fetchall()
        return [dict(r) for r in rows]
