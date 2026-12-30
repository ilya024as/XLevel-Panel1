"""XGPT AUTOMOUSE · Interactive Terminal Runtime.

Manages persistent pseudo-terminals (PTY) or bi-directional subshell sessions
connected to the managed workspace runtime.
Never simulates output — communicates with real processes.
"""
from __future__ import annotations

import os
import pty
import select
import subprocess
import termios
import threading
import uuid
from pathlib import Path
from typing import Dict, Optional


class TerminalSession:
    def __init__(self, session_id: str, master_fd: int, pid: int, cwd: Path):
        self.session_id = session_id
        self.master_fd = master_fd
        self.pid = pid
        self.cwd = cwd
        self.alive = True
        self.output_buffer: list[str] = []
        self._lock = threading.Lock()

    def append_output(self, text: str):
        with self._lock:
            self.output_buffer.append(text)
            # Keep reasonable scrollback in memory (~100KB)
            if len(self.output_buffer) > 2000:
                self.output_buffer = self.output_buffer[-1000:]

    def read_buffer(self) -> str:
        with self._lock:
            content = "".join(self.output_buffer)
            self.output_buffer.clear()
            return content


class TerminalManager:
    """Manages real interactive terminal sessions with PTY support."""

    def __init__(self, default_cwd: Path):
        self.default_cwd = default_cwd
        self.sessions: Dict[str, TerminalSession] = {}
        self._threads: Dict[str, threading.Thread] = {}
        self._lock = threading.Lock()

    def spawn(self, cols: int = 80, rows: int = 24, cwd: Optional[Path] = None) -> str:
        session_id = str(uuid.uuid4())[:8]
        work_dir = cwd or self.default_cwd

        master_fd, slave_fd = pty.openpty()

        env = os.environ.copy()
        env["TERM"] = "xterm-256color"
        env["LANG"] = "en_US.UTF-8"

        pid = subprocess.Popen(
            ["/bin/bash"],
            preexec_fn=os.setsid,
            stdin=slave_fd,
            stdout=slave_fd,
            stderr=slave_fd,
            cwd=str(work_dir),
            env=env
        ).pid

        os.close(slave_fd)

        session = TerminalSession(session_id, master_fd, pid, work_dir)
        with self._lock:
            self.sessions[session_id] = session

        reader_t = threading.Thread(
            target=self._reader_loop,
            args=(session,),
            daemon=True
        )
        self._threads[session_id] = reader_t
        reader_t.start()

        return session_id

    def _reader_loop(self, session: TerminalSession):
        while session.alive:
            try:
                r, _, _ = select.select([session.master_fd], [], [], 0.1)
                if session.master_fd in r:
                    data = os.read(session.master_fd, 4096)
                    if not data:
                        break
                    session.append_output(data.decode("utf-8", "replace"))
            except (OSError, ValueError):
                break
        session.alive = False

    def write(self, session_id: str, data: str) -> bool:
        session = self.sessions.get(session_id)
        if not session or not session.alive:
            return False
        try:
            os.write(session.master_fd, data.encode("utf-8"))
            return True
        except OSError:
            return False

    def read(self, session_id: str) -> str:
        session = self.sessions.get(session_id)
        if not session:
            return ""
        return session.read_buffer()

    def kill(self, session_id: str) -> bool:
        with self._lock:
            session = self.sessions.pop(session_id, None)
        if not session:
            return False
        session.alive = False
        try:
            os.kill(session.pid, 9)
        except OSError:
            pass
        try:
            os.close(session.master_fd)
        except OSError:
            pass
        return True

    def list_sessions(self) -> list[dict]:
        with self._lock:
            return [
                {
                    "id": s.session_id,
                    "pid": s.pid,
                    "alive": s.alive,
                    "cwd": str(s.cwd)
                }
                for s in self.sessions.values()
            ]

    def get_or_create_default(self) -> str:
        with self._lock:
            alive = [s.session_id for s in self.sessions.values() if s.alive]
            if alive:
                return alive[0]
        return self.spawn()
