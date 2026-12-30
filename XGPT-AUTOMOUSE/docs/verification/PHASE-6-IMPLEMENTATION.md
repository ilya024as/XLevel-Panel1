# XGPT AUTOMOUSE — Phase 6 Implementation Architecture Report

**Date:** 2026-12-30  
**Repository:** `https://github.com/ilya024as/XLevel-Panel1`  
**Phase:** Phase 6 — Premium AI Experience, Intelligent UI & Professional Terminal  

---

## 1. Architectural Transformation & 4 Primary Tabs

As mandated by user experience requirements, the technical raw capability registry was removed as a primary user-facing tab and absorbed into the AI Core's internal self-awareness engine. The application navigation now consists of **exactly four primary mobile-first destinations**:

1. **گفتگو (Intelligent Chat)**:
   - ChatGPT / DeepSeek caliber conversational experience with XGPT Cyber Glass aesthetics.
   - Conversation session selector, persistent chat history backed by SQLite, agent activity drawer, multiline auto-expanding composer, and real-time state progress.
2. **فضای کار (Workspace)**:
   - Integrated file tree browser and code editor.
   - Direct read/write endpoints (`/api/workspace/files`, `/api/workspace/file/read`, `/api/workspace/file/write`) with strict path traversal boundaries.
3. **ترمینال (Professional Terminal)**:
   - True interactive pseudo-terminal (PTY) backed by `runtime/terminal.py` using `pty.openpty()`.
   - Compact professional toolbar: Session dropdown, New Session (+), CWD display, Clear Buffer, and Kill Session.
   - Non-blocking polling stream with subshell input delivery.
4. **تنظیمات (Settings & Providers)**:
   - First-class provider management for **FreeToken**.
   - Endpoints for saving credentials and base URL securely with credential masking (`/api/providers/freetoken/save`).
   - Real connection probe test and model catalog retrieval (`/api/providers/freetoken/test`).
   - General runtime diagnostics and Execution Gateway security policy display.

---

## 2. API Endpoints Added & Verified

- `POST /api/conversations/new`: Generates new conversation session.
- `GET /api/conversations`: Lists saved conversation sessions.
- `GET /api/conversations/<id>/messages`: Fetches persistent message history.
- `POST /api/terminal/session/create`: Spawns persistent PTY subshell.
- `GET /api/terminal/session/list`: Lists running PTY sessions.
- `POST /api/terminal/session/write`: Dispatches stdin characters to PTY.
- `GET /api/terminal/session/read?id=<id>`: Streams stdout/stderr scrollback.
- `POST /api/terminal/session/kill`: Terminates interactive session cleanly.
- `GET /api/providers/freetoken/status`: Returns masked configuration and connection state.
- `POST /api/providers/freetoken/save`: Saves endpoint and API key without leaking in logs.
- `POST /api/providers/freetoken/test`: Performs live provider probe.
- `GET /api/workspace/files`: Lists project files.
- `GET /api/workspace/file/read`: Reads file contents safely.
- `POST /api/workspace/file/write`: Writes/edits file contents safely within boundary.
