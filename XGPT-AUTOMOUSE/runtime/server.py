"""XGPT AUTOMOUSE · HTTP API and Static Server.

Provides endpoints for:
- /api/greeting: returns Intelligent Capability Greeting
- /api/capabilities: live capabilities list
- /api/chat: Persian conversation processing
- /api/probes/run: trigger live capability probe suite
- /api/terminal: terminal command execution & session management
- /api/upgrades: upgrade advisor recommendations
- /api/system/health: system metrics & live status
- Serving the Cyber Glass mobile-first UI
"""
from __future__ import annotations

import json
import mimetypes
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse


class XGPTServer:
    def __init__(self, host: str, port: int, assistant: Any, dashboard_dir: Path):
        self.host = host
        self.port = port
        self.assistant = assistant
        self.dashboard_dir = dashboard_dir
        self.httpd = None

    def create_handler(self):
        assistant = self.assistant
        dashboard_dir = self.dashboard_dir

        class Handler(BaseHTTPRequestHandler):
            def _send_json(self, data: Any, status: int = 200):
                payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(payload)))
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type")
                self.end_headers()
                self.wfile.write(payload)

            def do_OPTIONS(self):
                self.send_response(200)
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type")
                self.end_headers()

            def do_GET(self):
                parsed = urlparse(self.path)
                path = parsed.path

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
                    self._send_json({
                        "status": "online",
                        "total_capabilities": len(caps),
                        "available_capabilities": avail,
                        "freetoken_configured": assistant.settings.get("freetoken", {}).get("base_url") != ""
                    })
                    return

                # Static files
                if path == "/" or path == "":
                    file_path = dashboard_dir / "index.html"
                else:
                    rel = path.lstrip("/")
                    file_path = dashboard_dir / rel

                if file_path.is_file():
                    mime, _ = mimetypes.guess_type(str(file_path))
                    mime = mime or "application/octet-stream"
                    content = file_path.read_bytes()
                    self.send_response(200)
                    self.send_header("Content-Type", f"{mime}; charset=utf-8" if "text" in mime or "json" in mime or "javascript" in mime else mime)
                    self.send_header("Content-Length", str(len(content)))
                    self.end_headers()
                    self.wfile.write(content)
                else:
                    self.send_error(404, "Not Found")

            def do_POST(self):
                parsed = urlparse(self.path)
                path = parsed.path
                length = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(length).decode("utf-8", "replace") if length > 0 else "{}"
                try:
                    data = json.loads(body)
                except Exception:
                    data = {}

                if path == "/api/chat":
                    message = data.get("message", "")
                    res = assistant.handle_message(message)
                    self._send_json(res)
                    return

                elif path == "/api/probes/run":
                    results = assistant.run_all_probes()
                    self._send_json({"status": "completed", "results": results})
                    return

                elif path == "/api/terminal/exec":
                    cmd = data.get("command", "")
                    try:
                        out = assistant.gateway.execute_command(cmd)
                        self._send_json(out)
                    except Exception as e:
                        self._send_json({"status": "FAILED", "stderr": str(e)}, status=400)
                    return

                self.send_error(404, "Endpoint Not Found")

        return Handler

    def start(self):
        handler_class = self.create_handler()
        self.httpd = HTTPServer((self.host, self.port), handler_class)
        print(f"[XGPT AUTOMOUSE] Server running at http://{self.host}:{self.port}")
        try:
            self.httpd.serve_forever()
        except KeyboardInterrupt:
            self.httpd.server_close()
