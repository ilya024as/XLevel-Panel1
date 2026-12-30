# XGPT AUTOMOUSE — Phase 6.1 Threat Model & Security Audit

**Date:** 2026-12-30  
**Audit Target:** XGPT AUTOMOUSE Server, Terminal PTY, Workspace & Provider Secret Storage  

---

## 1. Threat Model & Mitigations Implemented

| Threat ID | Threat Vector | Risk Tier | Mitigation Applied (Phase 6.1) | Verified By Test |
| :--- | :--- | :--- | :--- | :--- |
| **SEC-CSRF** | Cross-Origin Browser Request Abuse | **P0** | Strict `Origin` & `Referer` inspection in `runtime/server.py`. Rejects external origins with HTTP 403. | `test_server_cross_origin_defense` (**PASS**) |
| **SEC-TOK** | Predictable Terminal PTY Session IDs | **P0** | Upgraded from 8-char prefix to 128-bit cryptographically secure hex tokens (`secrets.token_hex(16)`). | `test_terminal_security_and_token_entropy` (**PASS**) |
| **SEC-BUFF** | Terminal PTY Buffer Flooding / Memory DoS | **P1** | Input writes bounded to max 64KB. Scrollback buffer ring-buffered to max 2,000 entries. | `test_terminal_security_and_token_entropy` (**PASS**) |
| **SEC-ESC** | Workspace Symlink Boundary Escape | **P0** | Path resolution resolves canonical symlinks (`Path.resolve()`) and asserts canonical containment within `workspace_root`. | `test_workspace_symlink_escape_blocked` (**PASS**) |
| **SEC-KEY** | Plaintext API Key Exposure in Configuration | **P0** | Created dedicated `security/secrets.py` (`SecretStore`) writing to `.secrets.json` with POSIX `0600` permissions. Cleared plaintext `api_key` from `config/settings.json`. | `test_secret_store_permissions_and_masking` (**PASS**) |
| **SEC-MASK** | Accidental Key Wipe on Unchanged Form Save | **P1** | Implemented `is_masked_placeholder`: if frontend sends unchanged placeholder `••••••••<last4>`, stored secret is preserved. | `test_freetoken_provider_management` (**PASS**) |
