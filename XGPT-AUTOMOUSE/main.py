"""XGPT AUTOMOUSE · Main Entrypoint.

Starts the autonomous operating environment, initializes persistent memory,
runs initial capability probes, and launches the Cyber Glass workstation UI.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

# Ensure root is in sys.path
BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from core.memory.store import MemoryStore
from core.self_awareness.registry import CapabilityRegistry
from orchestration.execution_gateway.gateway import ExecutionGateway
from runtime.assistant import XGPTAssistant
from runtime.server import XGPTServer


def main():
    print("=" * 65)
    print("  XGPT AUTOMOUSE — Autonomous AI Engineering Operating Environment")
    print("=" * 65)

    config_path = BASE_DIR / "config" / "settings.json"
    if config_path.is_file():
        settings = json.loads(config_path.read_text(encoding="utf-8"))
    else:
        settings = {}

    db_path = BASE_DIR / "database" / "xgpt.db"
    store = MemoryStore(db_path)

    registry = CapabilityRegistry(store.conn)
    workspace_root = BASE_DIR / "workspace"
    workspace_root.mkdir(parents=True, exist_ok=True)

    gateway = ExecutionGateway(workspace_root, store, settings)
    assistant = XGPTAssistant(workspace_root, store, registry, gateway, settings)

    print("\n[+] Running initial Capability Probes...")
    probe_results = assistant.run_all_probes()
    for cap_id, res in probe_results.items():
        state = res.get("state", "UNKNOWN")
        detail = res.get("detail", "")
        print(f"  - {cap_id:22} : [{state:22}] {detail[:40]}")

    server_cfg = settings.get("server", {})
    host = server_cfg.get("host", "127.0.0.1")
    port = int(server_cfg.get("port", 8080))
    max_req_bytes = int(server_cfg.get("max_request_bytes", 1048576))

    dashboard_dir = BASE_DIR / "apps" / "dashboard"
    server = XGPTServer(host, port, assistant, dashboard_dir, max_request_bytes=max_req_bytes)
    server.start()


if __name__ == "__main__":
    main()
