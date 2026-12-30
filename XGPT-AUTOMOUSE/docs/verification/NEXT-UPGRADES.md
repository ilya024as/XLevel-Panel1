# XGPT AUTOMOUSE — Evidence-Driven Next Upgrades

**Date:** 2026-12-30  
**Target:** High-Value Roadmap for XGPT AUTOMOUSE  

---

## 1. Top Recommended Next Upgrades (Ranked by Evidence & Impact)

| Priority | Proposed Upgrade | Evidence & Reason | Required Dependencies | Risk Level |
| :--- | :--- | :--- | :--- | :--- |
| **P1** | **Local FreeToken Instance Runner** | FreeToken source is cloned in `engines/freetoken/upstream`. Building and running it locally (`npm run start` on port 3000) will allow local model pooling and auto-smart testing without relying on third-party hosting. | Node.js v20+, npm packages | Low (runs on local port) |
| **P2** | **OpenCode Local Mock & Offline Provider Profile** | Configure an isolated XGPT OpenCode profile in `config/opencode-profile.json` pointing to local test server to allow 100% offline unit tests for engineering code generation. | OpenCode CLI | Low (isolated profile) |
| **P3** | **WebSocket Support for Live Terminal Streaming** | Currently, terminal commands run over polling/POST `/api/terminal/exec`. Adding a lightweight WebSocket handler will provide continuous real-time PTY character streaming to the Cyber Glass frontend. | Python `websockets` or stdlib frame handler | Low |
| **P4** | **Android Termux Companion Bridge** | Create an explicit Termux installation script and local socket adapter so that when XGPT runs on Android under Termux / Debian PRoot, it can seamlessly read battery, sensor, and storage data via Termux:API. | Termux environment, `termux-api` | Low (user opt-in) |
