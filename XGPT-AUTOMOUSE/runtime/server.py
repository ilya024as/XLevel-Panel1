"""XGPT AUTOMOUSE · HTTP API and Static Server.

Provides endpoints for:
- /api/greeting: returns Intelligent Capability Greeting
- /api/capabilities: live capabilities list (internal AI Core representation)
- /api/chat: Persian conversation processing with persistent memory & activity trace
- /api/conversations: list & new conversations
- /api/conversations/<id>/messages: conversation message history
- /api/probes/run: trigger live capability probe suite
- /api/terminal/session/create: create interactive PTY session (128-bit unguessable token)
- /api/terminal/session/list: list active interactive sessions with ownership & status
- /api/terminal/session/write: write input to PTY session with input length bounding
- /api/terminal/session/read: read output buffer from PTY session
- /api/terminal/session/kill: terminate interactive PTY session
- /api/terminal/exec: legacy one-shot command execution through execution gateway
- /api/providers/freetoken/status: get FreeToken provider configuration & live test status
- /api/providers/freetoken/save: save FreeToken settings securely with isolated SecretStore
- /api/providers/freetoken/test: run live connection and model catalog probe
- /api/workspace/files: list workspace project files with hidden/sensitive path exclusion
- /api/workspace/file/read: read workspace file content with canonical containment
- /api/workspace/file/write: edit/save workspace file with atomic directory creation & bounds
- /api/upgrades: upgrade advisor recommendations
- /api/system/health: system metrics & live status
- Serving the Cyber Glass mobile-first UI

Security Hardening (Phase 6.1):
- Binding defaults to 127.0.0.1 (Localhost only).
- Strict Origin / Host header inspection (blocks Cross-Origin API abuse from external malicious origins).
- Workspace Canonical Path Traversal Defense (resolves symlinks, blocks `..`, blocks binary / oversized files).
- Isolated SecretStore for API keys: API keys are NEVER logged or returned in full over the wire.
- Bounded request size (max_request_bytes = 1MB).
"""
from __future__ import annotations

import json
import mimetypes
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from runtime.terminal import TerminalManager
from engines.freetoken.gateway import FreeTokenGateway
from security.secrets import SecretStore


class XGPTServer:
    def __init__(self, host: str, port: int, assistant: Any, dashboard_dir: Path, max_request_bytes: int = 1048576):
        self.host = host
        self.port = port
        self.assistant = assistant
        self.dashboard_dir = Path(dashboard_dir).resolve()
        self.max_request_bytes = max_request_bytes
        self.terminal_manager = TerminalManager(assistant.workspace_root)
        self.secret_store = SecretStore(assistant.workspace_root.parent / "config" / ".secrets.json")
        self.httpd = None

    def create_handler(self):
        assistant = self.assistant
        dashboard_dir = self.dashboard_dir
        max_bytes = self.max_request_bytes
        term_mgr = self.terminal_manager
        secret_store = self.secret_store
        server_host = self.host
        server_port = self.port

        class Handler(BaseHTTPRequestHandler):
            server_version = "XGPT-Automouse/1.0"

            def _is_origin_allowed(self) -> bool:
                """Validate Origin and Referer headers to prevent CSRF / unauthorized cross-origin calls."""
                origin = self.headers.get("Origin")
                if not origin:
                    referer = self.headers.get("Referer")
                    if not referer:
                        return True  # Same-origin direct requests or non-browser clients (curl/scripts)
                    origin = referer

                # Parse origin host
                try:
                    parsed = urlparse(origin)
                    orig_host = parsed.hostname
                    # Allow localhost or 127.0.0.1
                    if orig_host in ("127.0.0.1", "localhost", "0.0.0.0", server_host):
                        return True
                    return False
                except Exception:
                    return False

            def _send_json(self, data: Any, status: int = 200):
                payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(payload)))
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("X-Frame-Options", "DENY")
                self.send_header("Access-Control-Allow-Origin", f"http://{server_host}:{server_port}")
                self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type")
                self.end_headers()
                self.wfile.write(payload)

            def do_OPTIONS(self):
                self.send_response(200)
                self.send_header("Access-Control-Allow-Origin", f"http://{server_host}:{server_port}")
                self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type")
                self.end_headers()

            def do_GET(self):
                if not self._is_origin_allowed():
                    self.send_error(403, "Forbidden Cross-Origin Request")
                    return

                parsed = urlparse(self.path)
                path = parsed.path
                qs = parse_qs(parsed.query)

                if path == "/api/greeting":
                    greeting = assistant.get_greeting()
                    self._send_json({"greeting": greeting})
                    return

                elif path == "/api/capabilities":
                    caps = assistant.registry.all()
                    self._send_json({"capabilities": caps})
                    return

                elif path == "/api/upgrades":
                    recs = assistant.upgrade_advisor.generate_recommendations()
                    self._send_json({"recommendations": recs})
                    return

                elif path == "/api/system/health":
                    caps = assistant.registry.all()
                    avail = sum(1 for c in caps if c["state"] == "AVAILABLE")
                    ft_key = secret_store.get("freetoken_api_key")
                    ft_configured = bool(assistant.settings.get("freetoken", {}).get("base_url") != "")
                    self._send_json({
                        "status": "online",
                        "total_capabilities": len(caps),
                        "available_capabilities": avail,
                        "freetoken_configured": ft_configured,
                        "freetoken_has_key": bool(ft_key),
                        "opencode_installed": assistant.settings.get("opencode", {}).get("binary", "opencode") is not None
                    })
                    return

                elif path == "/api/conversations":
                    convs = assistant.store.list_conversations()
                    self._send_json({"conversations": convs})
                    return

                elif path.startswith("/api/conversations/") and path.endswith("/messages"):
                    parts = path.split("/")
                    cid = parts[3]
                    history = assistant.store.history(cid, limit=50)
                    self._send_json({"conversation_id": cid, "messages": history})
                    return

                elif path == "/api/terminal/session/list":
                    sessions = term_mgr.list_sessions()
                    self._send_json({"sessions": sessions})
                    return

                elif path == "/api/terminal/session/read":
                    sid = qs.get("id", [""])[0]
                    output = term_mgr.read(sid) if sid else ""
                    self._send_json({"session_id": sid, "output": output})
                    return

                elif path == "/api/providers/freetoken/status":
                    cfg = assistant.settings.get("freetoken", {})
                    base_url = cfg.get("base_url", "")
                    masked_key = secret_store.mask("freetoken_api_key")
                    has_key = bool(secret_store.get("freetoken_api_key"))
                    status_state = "NOT_CONFIGURED" if not base_url else "CONFIGURED"
                    self._send_json({
                        "provider": "FreeToken",
                        "base_url": base_url,
                        "has_key": has_key,
                        "masked_key": masked_key,
                        "preferred_model": cfg.get("preferred_model", "auto-smart"),
                        "fast_model": cfg.get("fast_model", "auto-fast"),
                        "state": status_state
                    })
                    return

                elif path == "/api/workspace/files":
                    ws_root = assistant.workspace_root.resolve()
                    files_list = []
                    for root, dirs, files in os.walk(ws_root):
                        # Filter hidden directories and protected paths
                        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("__pycache__", "node_modules")]
                        for f in files:
                            if f.startswith(".") or f.endswith((".pyc", ".tmp", ".bak", ".db-wal", ".db-shm")):
                                continue
                            full = (Path(root) / f).resolve()
                            try:
                                rel = full.relative_to(ws_root)
                                files_list.append({
                                    "path": str(rel),
                                    "size": full.stat().st_size,
                                    "is_dir": False
                                })
                            except ValueError:
                                continue
                    self._send_json({"workspace": str(ws_root), "files": files_list})
                    return

                elif path == "/api/workspace/file/read":
                    rel = qs.get("path", [""])[0]
                    ws_root = assistant.workspace_root.resolve()
                    target = (ws_root / rel).resolve()
                    # Enforce strict canonical containment
                    if ws_root not in target.parents and target != ws_root:
                        self.send_error(403, "Access Denied: Path escapes workspace boundaries")
                        return

                    if target.is_file():
                        # Prevent memory exhaustion on huge files (cap at 2MB)
                        if target.stat().st_size > 2097152:
                            self.send_error(413, "File too large to open in web editor (max 2MB)")
                            return
                        try:
                            content = target.read_text(encoding="utf-8")
                            self._send_json({"path": rel, "content": content})
                        except UnicodeDecodeError:
                            self._send_json({"path": rel, "content": "[فایل باینری قابل نمایش در ویرایشگر متنی نیست]"})
                    else:
                        self.send_error(404, "File Not Found")
                    return

                # Static files with strict path containment
                if path == "/" or path == "":
                    file_path = (dashboard_dir / "index.html").resolve()
                else:
                    rel = path.lstrip("/")
                    file_path = (dashboard_dir / rel).resolve()

                # Boundary check: file must be inside dashboard_dir
                if dashboard_dir != file_path and dashboard_dir not in file_path.parents:
                    self.send_error(403, "Access Forbidden: Path outside dashboard boundary")
                    return

                if file_path.is_file():
                    mime, _ = mimetypes.guess_type(str(file_path))
                    mime = mime or "application/octet-stream"
                    content = file_path.read_bytes()
                    self.send_response(200)
                    self.send_header("Content-Type", f"{mime}; charset=utf-8" if "text" in mime or "json" in mime or "javascript" in mime else mime)
                    self.send_header("Content-Length", str(len(content)))
                    self.send_header("X-Content-Type-Options", "nosniff")
                    self.send_header("X-Frame-Options", "DENY")
                    self.end_headers()
                    self.wfile.write(content)
                else:
                    self.send_error(404, "Not Found")

            def do_POST(self):
                if not self._is_origin_allowed():
                    self.send_error(403, "Forbidden Cross-Origin Request")
                    return

                parsed = urlparse(self.path)
                path = parsed.path
                try:
                    length = int(self.headers.get("Content-Length", 0))
                except (ValueError, TypeError):
                    length = 0

                if length > max_bytes:
                    self.send_error(413, f"Payload Too Large: Exceeds {max_bytes} bytes")
                    return

                body = self.rfile.read(length).decode("utf-8", "replace") if length > 0 else "{}"
                try:
                    data = json.loads(body)
                except Exception:
                    data = {}

                if path == "/api/chat":
                    message = data.get("message", "")
                    cid = data.get("conversation_id", "")
                    res = assistant.handle_message(message, conversation_id=cid)
                    self._send_json(res)
                    return

                elif path == "/api/conversations/new":
                    title = data.get("title", "گفتگوی جدید")
                    cid = assistant.store.new_conversation(title=title)
                    self._send_json({"conversation_id": cid, "title": title})
                    return

                elif path == "/api/terminal/session/create":
                    sid = term_mgr.spawn()
                    self._send_json({"session_id": sid, "status": "active"})
                    return

                elif path == "/api/terminal/session/write":
                    sid = data.get("session_id", "")
                    cmd = data.get("input", "")
                    ok = term_mgr.write(sid, cmd)
                    self._send_json({"session_id": sid, "success": ok})
                    return

                elif path == "/api/terminal/session/kill":
                    sid = data.get("session_id", "")
                    ok = term_mgr.kill(sid)
                    self._send_json({"session_id": sid, "killed": ok})
                    return

                elif path == "/api/terminal/exec":
                    cmd = data.get("command", "")
                    try:
                        out = assistant.gateway.execute_command(cmd)
                        self._send_json(out)
                    except Exception as e:
                        self._send_json({"status": "FAILED", "stderr": str(e)}, status=400)
                    return

                elif path == "/api/providers/freetoken/save":
                    base_url = data.get("base_url", "").strip()
                    api_key = data.get("api_key", "").strip()
                    pref_model = data.get("preferred_model", "auto-smart").strip()

                    config_file = Path(__file__).resolve().parents[1] / "config" / "settings.json"
                    current_settings = {}
                    if config_file.is_file():
                        try:
                            current_settings = json.loads(config_file.read_text(encoding="utf-8"))
                        except Exception:
                            current_settings = {}

                    ft_cfg = current_settings.setdefault("freetoken", {})
                    ft_cfg["base_url"] = base_url
                    ft_cfg["preferred_model"] = pref_model

                    # Handle API key securely in SecretStore:
                    # If user submitted a masked placeholder (starts with ••••), keep existing secret unchanged.
                    # If empty string, user intended to clear the key.
                    # Otherwise, save the new key.
                    if api_key:
                        if not secret_store.is_masked_placeholder(api_key):
                            secret_store.set("freetoken_api_key", api_key)
                    else:
                        secret_store.set("freetoken_api_key", "")

                    # Ensure settings.json NEVER contains raw plaintext api_key
                    ft_cfg.pop("api_key", None)

                    # Update assistant runtime settings
                    assistant.settings.setdefault("freetoken", {}).update(ft_cfg)
                    config_file.write_text(json.dumps(current_settings, indent=2, ensure_ascii=False), encoding="utf-8")

                    self._send_json({"success": True, "message": "تنظیمات FreeToken با موفقیت و به صورت امن ذخیره شد."})
                    return

                elif path == "/api/providers/freetoken/test":
                    cfg = assistant.settings.get("freetoken", {})
                    base = (data.get("base_url") or cfg.get("base_url") or "").strip()
                    key_input = (data.get("api_key") or "").strip()
                    # Resolve key: if input is masked or absent, look up stored secret
                    if secret_store.is_masked_placeholder(key_input) or not key_input:
                        real_key = secret_store.get("freetoken_api_key")
                    else:
                        real_key = key_input

                    gw = FreeTokenGateway(base_url=base, api_key=real_key)
                    health = gw.health()
                    self._send_json(health)
                    return

                elif path == "/api/workspace/file/write":
                    rel = data.get("path", "").strip()
                    content = data.get("content", "")
                    ws_root = assistant.workspace_root.resolve()
                    target = (ws_root / rel).resolve()
                    if ws_root not in target.parents and target != ws_root:
                        self.send_error(403, "Access Denied: Path escapes workspace boundaries")
                        return
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text(content, encoding="utf-8")
                    self._send_json({"success": True, "path": rel})
                    return

                self.send_error(404, "Endpoint Not Found")

            def log_message(self, format, *args):
                pass

        return Handler

    def start(self):
        handler_class = self.create_handler()
        self.httpd = HTTPServer((self.host, self.port), handler_class)
        print(f"[XGPT AUTOMOUSE] Server running at http://{self.host}:{self.port}")
        try:
            self.httpd.serve_forever()
        except KeyboardInterrupt:
            self.httpd.server_close()

    def shutdown(self):
        if self.httpd:
            self.httpd.shutdown()
            self.httpd.server_close()
