# XGPT AUTOMOUSE — FreeToken Real Integration & Contract Verification

**Date:** 2026-12-30  
**Upstream Repository:** `https://github.com/V-Groups-Foundations/freetoken.git` (cloned to `engines/freetoken/upstream`)  
**License:** MIT  
**Tech Stack:** TypeScript, Next.js, Drizzle ORM, SQLite / LibSQL  

---

## 1. Upstream Source Audit & Verified API Contract

Inspection of `engines/freetoken/upstream/src/server/v1.ts` and `stream.ts` confirmed the exact API contract:

- **Model Catalog Endpoint:** `GET /api/v1/models`
  - Returns: `{ "object": "list", "data": [{ "id": "auto-smart", ... }, { "id": "auto-fast", ... }] }`
  - Verified default models:
    - `auto-smart`: Task-aware router selecting best reasoning and agent model with remaining quota.
    - `auto-fast`: High-speed low-latency tier.
- **Completions Endpoint:** `POST /api/v1/chat/completions`
  - OpenAI-compatible JSON payload: `{ "model": "auto-smart", "messages": [...], "stream": true/false }`
  - Supports SSE streaming format: `data: {"choices": [{"delta": {"content": "..."}}]}` ending in `data: [DONE]`.
  - Supports custom task headers: `x-freetoken-task: reasoning | agent | code | review`.

---

## 2. Integration Status & Live Probe Results

| Dimension | Verified Status | Evidence / Detail |
| :--- | :--- | :--- |
| **Source Inspected** | **PASS** | Upstream cloned and audited in `engines/freetoken/upstream`. |
| **Adapter Implemented** | **PASS** | `engines/freetoken/gateway.py` implements OpenAI-compatible chat, streaming, and health checks. |
| **Endpoint Reachable** | **BLOCKED** | Sandbox outbound network egress restricts connections to `github.com`, `registry.npmjs.org`, and `pypi.org`. Public Vercel FreeToken URL terminates with SSL EOF. |
| **Authentication Verified** | **BLOCKED** | Requires external API keys or reachable instance. |
| **Generation Verified** | **NOT TESTED** | Blocked by sandbox egress whitelist. |
| **Streaming Verified** | **NOT TESTED** | Blocked by sandbox egress whitelist. |
| **Tool Calling Verified** | **NOT TESTED** | Blocked by sandbox egress whitelist. |
| **End-to-End Integration** | **PARTIAL** | Complete client implementation ready; awaits local instance or open network. |

**Honesty Guarantee:** XGPT AUTOMOUSE never simulates model responses. When FreeToken is unreachable, the system explicitly reports the blocker in Persian and falls back to local diagnostic and execution capabilities.
