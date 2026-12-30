# XGPT AUTOMOUSE — Phase 6.2.1 Security & Archive Protection Audit

**Date:** 2026-12-30  
**Phase:** 6.2.1 Deployment Integrity Hardening  
**Severity Tier:** P0 (Critical Storage & Process Security)  

---

## 1. Threat Model & Mitigations Implemented

| Threat ID | Threat Vector | Mitigation Applied | Validation Evidence |
| :--- | :--- | :--- | :--- |
| **ARCH-TRAV** | `../` Path Traversal in Tar Archives | Pre-extraction inspection scans every member path. Members containing `..` are immediately rejected before touching disk. | `test_restore_rejects_path_traversal` (**PASS**) |
| **ARCH-ABS** | Absolute Paths (`/etc/shadow`) in Archives | Members starting with `/` or `\` are rejected with `ArchiveSecurityError`. | `test_restore_rejects_absolute_path` (**PASS**) |
| **ARCH-SYM** | Symlink / Hardlink Escape Targets | Link targets are checked: absolute targets and traversal targets (`../`) trigger rejection. | `test_restore_rejects_symlink_escape` (**PASS**) |
| **ARCH-DEV** | Malicious Device Nodes / FIFOs | `m.isdev()`, `m.ischr()`, `m.isblk()`, `m.isfifo()` checks reject special files. | Inspected & Tested in `installer/safe_restore.py` |
| **ARCH-BOMB** | Tar/Zip Bomb Denial of Service | Hard caps enforced: Max 250MB compressed archive, Max 50,000 members, Max 500MB uncompressed footprint. | Inspected in `installer/safe_restore.py` |
| **PROC-REUSE** | Unrelated Process Signalling / Stale PID Reuse | `verify_process_ownership` verifies `/proc/$pid/cmdline` matches `main.py` and `ROOT_DIR` before sending `SIGTERM` or `SIGKILL`. Unrelated processes are never signaled. | `test_lifecycle_refuses_to_kill_unrelated_process` (**PASS**) |
