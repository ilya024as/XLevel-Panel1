# XGPT AUTOMOUSE — Phase 6 Device Verification & Run Guide

**Target Hardware:** POCO X7 Pro · Android 14/15 · Termux / PRoot Debian ARM64  

---

## 1. Launching the Updated Phase 6 Experience on Device

```bash
# 1. Pull / update latest version in Termux
cd ~/work/XGPT-AUTOMOUSE
xgpt upgrade

# 2. Start or restart server
xgpt restart

# 3. Verify server status
xgpt status
```

Open browser at:
👉 **`http://127.0.0.1:8080`**

### Verifying the 4 Tabs on Android:
1. **💬 گفتگو:** Create new chat session, send natural Persian engineering queries, observe agent activity drawer.
2. **📁 فضای کار:** Browse workspace files, click any file to edit, save modifications.
3. **💻 ترمینال:** Interactive PTY Bash session. Type commands, clear screen, switch or kill sessions via toolbar.
4. **⚙️ تنظیمات:** Open Providers tab to configure FreeToken URL & API Key, test live connection, and view security policy.
