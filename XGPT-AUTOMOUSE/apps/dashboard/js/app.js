/* XGPT AUTOMOUSE · Unified Mobile-First Application Controller (Phase 6) */

document.addEventListener("DOMContentLoaded", () => {
  // 1. Navigation Between Exactly 4 Tabs
  const navButtons = document.querySelectorAll(".app-tabs-nav .nav-btn");
  const viewPanels = document.querySelectorAll(".app-main-content .view-panel");

  navButtons.forEach(btn => {
    btn.addEventListener("click", () => {
      navButtons.forEach(b => b.classList.remove("active"));
      viewPanels.forEach(p => p.classList.remove("active"));

      btn.classList.add("active");
      const targetTab = btn.dataset.tab;
      const panel = document.getElementById(`tab-${targetTab}`);
      if (panel) panel.classList.add("active");

      // Lazy load tab data
      if (targetTab === "workspace") loadWorkspaceFiles();
      if (targetTab === "terminal") ensureTerminalSession();
      if (targetTab === "settings") loadProviderSettings();
    });
  });

  // 2. Settings Sub-Navigation
  const settingsSubNavs = document.querySelectorAll(".settings-nav-item");
  settingsSubNavs.forEach(item => {
    item.addEventListener("click", () => {
      settingsSubNavs.forEach(s => s.classList.remove("active"));
      document.querySelectorAll(".settings-card").forEach(c => c.classList.remove("active"));

      item.classList.add("active");
      const subTarget = item.dataset.sub;
      const targetCard = document.getElementById(`settings-section-${subTarget}`);
      if (targetCard) targetCard.classList.add("active");
    });
  });

  // 3. Activity Drawer Toggle
  const activityHeader = document.getElementById("toggle-activity-drawer");
  const activityDrawer = document.getElementById("agent-activity-panel");
  if (activityHeader && activityDrawer) {
    activityHeader.addEventListener("click", () => {
      activityDrawer.classList.toggle("collapsed");
    });
  }

  // 4. Initial System Greeting and State
  loadGreeting();

  // 5. Intelligent Chat Management
  setupChat();

  // 6. Interactive Terminal Management
  setupTerminal();

  // 7. Workspace Management
  setupWorkspace();

  // 8. Provider Settings Management
  setupProviderSettings();
});

// =========================================================================
// CHAT SUBSYSTEM
// =========================================================================
let currentConversationId = "";

function setupChat() {
  const form = document.getElementById("chat-composer-form");
  const textarea = document.getElementById("chat-text-input");
  const btnNewChat = document.getElementById("btn-new-chat");

  // Auto-grow textarea on mobile
  textarea.addEventListener("input", () => {
    textarea.style.height = "auto";
    textarea.style.height = Math.min(textarea.scrollHeight, 120) + "px";
  });

  // Submit message
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const message = textarea.value.trim();
    if (!message) return;

    appendChatMessage("user", message);
    textarea.value = "";
    textarea.style.height = "auto";

    updateAgentActivity([{ step: "query", label: "در حال پردازش پیام در هسته مرکزی...", status: "active" }]);

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message, conversation_id: currentConversationId })
      });
      const data = await res.json();
      if (data.conversation_id) {
        currentConversationId = data.conversation_id;
      }
      if (data.activity && Array.isArray(data.activity)) {
        updateAgentActivity(data.activity);
      }
      appendChatMessage("assistant", data.reply || "پاسخی دریافت نشد.");
    } catch (err) {
      appendChatMessage("assistant", "خطا در برقراری ارتباط با سرور: " + err.message);
    }
  });

  btnNewChat.addEventListener("click", async () => {
    try {
      const res = await fetch("/api/conversations/new", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title: "گفتگوی جدید" })
      });
      const data = await res.json();
      currentConversationId = data.conversation_id;
      document.getElementById("chat-stream-feed").innerHTML = "";
      appendChatMessage("assistant", "گفتگوی جدید آغاز شد. بفرمایید چه کمکی در توسعه و مهندسی پروژه می‌توانم انجام دهم؟");
    } catch (err) {
      console.error("Error creating conversation:", err);
    }
  });
}

function appendChatMessage(role, content) {
  const feed = document.getElementById("chat-stream-feed");
  const row = document.createElement("div");
  row.className = `message-row row-${role}`;

  const bubble = document.createElement("div");
  bubble.className = `bubble-${role}`;

  if (role === "assistant") {
    const tag = document.createElement("div");
    tag.className = "assistant-name-tag";
    tag.textContent = "XGPT Core";
    bubble.appendChild(tag);
  }

  const textNode = document.createElement("div");
  textNode.className = "bubble-text";
  textNode.textContent = content;

  bubble.appendChild(textNode);
  row.appendChild(bubble);
  feed.appendChild(row);
  feed.scrollTop = feed.scrollHeight;
}

function updateAgentActivity(steps) {
  const container = document.getElementById("activity-steps-container");
  container.innerHTML = "";
  steps.forEach(s => {
    const item = document.createElement("div");
    item.className = "activity-step-item";
    item.textContent = `✓ ${s.label}`;
    container.appendChild(item);
  });
}

async function loadGreeting() {
  const greetingEl = document.getElementById("greeting-live-content");
  try {
    const res = await fetch("/api/greeting");
    const data = await res.json();
    if (data.greeting) greetingEl.textContent = data.greeting;
  } catch (err) {
    greetingEl.textContent = "هسته خودران XGPT AUTOMOUSE آماده دریافت دستورات است.";
  }
}

// =========================================================================
// TERMINAL SUBSYSTEM
// =========================================================================
let activeTerminalSessionId = "";
let terminalPollInterval = null;

function setupTerminal() {
  const form = document.getElementById("pro-terminal-form");
  const input = document.getElementById("pro-terminal-input");
  const btnNewSession = document.getElementById("btn-term-new-session");
  const btnClear = document.getElementById("btn-term-clear");
  const btnKill = document.getElementById("btn-term-kill");
  const sessionSelect = document.getElementById("term-session-select");

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const cmd = input.value;
    input.value = "";

    if (!activeTerminalSessionId) {
      await ensureTerminalSession();
    }

    try {
      await fetch("/api/terminal/session/write", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: activeTerminalSessionId, input: cmd + "\n" })
      });
      pollTerminalOutput();
    } catch (err) {
      console.error("Terminal write error:", err);
    }
  });

  btnNewSession.addEventListener("click", async () => {
    try {
      const res = await fetch("/api/terminal/session/create", { method: "POST" });
      const data = await res.json();
      activeTerminalSessionId = data.session_id;
      document.getElementById("pro-terminal-screen").textContent = `[نشست تعاملی PTY ${activeTerminalSessionId} ایجاد شد]\n`;
      refreshSessionList();
    } catch (err) {
      alert("خطا در ایجاد نشست جدید: " + err.message);
    }
  });

  btnClear.addEventListener("click", () => {
    document.getElementById("pro-terminal-screen").textContent = "";
  });

  btnKill.addEventListener("click", async () => {
    if (!activeTerminalSessionId) return;
    try {
      await fetch("/api/terminal/session/kill", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: activeTerminalSessionId })
      });
      document.getElementById("pro-terminal-screen").textContent += `\n[نشست ${activeTerminalSessionId} متوقف شد]\n`;
      refreshSessionList();
    } catch (err) {
      console.error("Kill error:", err);
    }
  });

  sessionSelect.addEventListener("change", () => {
    activeTerminalSessionId = sessionSelect.value;
    document.getElementById("pro-terminal-screen").textContent += `\n[تغییر به نشست: ${activeTerminalSessionId}]\n`;
  });
}

async function ensureTerminalSession() {
  if (activeTerminalSessionId) {
    startTerminalPolling();
    return;
  }

  try {
    const res = await fetch("/api/terminal/session/list");
    const data = await res.json();
    if (data.sessions && data.sessions.length > 0) {
      activeTerminalSessionId = data.sessions[0].id;
    } else {
      const createRes = await fetch("/api/terminal/session/create", { method: "POST" });
      const created = await createRes.json();
      activeTerminalSessionId = created.session_id;
    }
    refreshSessionList();
    startTerminalPolling();
  } catch (err) {
    console.error("Terminal session error:", err);
  }
}

async function refreshSessionList() {
  const select = document.getElementById("term-session-select");
  try {
    const res = await fetch("/api/terminal/session/list");
    const data = await res.json();
    select.innerHTML = "";
    (data.sessions || []).forEach(s => {
      const opt = document.createElement("option");
      opt.value = s.id;
      opt.textContent = `PTY ${s.id} (${s.alive ? 'فعال' : 'خاتمه‌یافته'})`;
      if (s.id === activeTerminalSessionId) opt.selected = true;
      select.appendChild(opt);
    });
  } catch (err) {
    console.error("Session list error:", err);
  }
}

function startTerminalPolling() {
  if (terminalPollInterval) clearInterval(terminalPollInterval);
  pollTerminalOutput();
  terminalPollInterval = setInterval(pollTerminalOutput, 800);
}

async function pollTerminalOutput() {
  if (!activeTerminalSessionId) return;
  const screen = document.getElementById("pro-terminal-screen");
  try {
    const res = await fetch(`/api/terminal/session/read?id=${encodeURIComponent(activeTerminalSessionId)}`);
    const data = await res.json();
    if (data.output) {
      screen.textContent += data.output;
      screen.scrollTop = screen.scrollHeight;
    }
  } catch (err) {
    // Suppress network polling flicker
  }
}

// =========================================================================
// WORKSPACE SUBSYSTEM
// =========================================================================
let currentOpenedFilePath = "";

function setupWorkspace() {
  const btnRefresh = document.getElementById("btn-refresh-files");
  const btnSave = document.getElementById("btn-save-file");

  btnRefresh.addEventListener("click", loadWorkspaceFiles);

  btnSave.addEventListener("click", async () => {
    if (!currentOpenedFilePath) return;
    const content = document.getElementById("file-editor-content").value;
    btnSave.disabled = true;
    btnSave.textContent = "در حال ذخیره...";

    try {
      const res = await fetch("/api/workspace/file/write", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ path: currentOpenedFilePath, content })
      });
      const data = await res.json();
      if (data.success) {
        btnSave.textContent = "ذخیره شد ✓";
        setTimeout(() => { btnSave.textContent = "ذخیره فایل"; btnSave.disabled = false; }, 1500);
      }
    } catch (err) {
      alert("خطا در ذخیره فایل: " + err.message);
      btnSave.disabled = false;
      btnSave.textContent = "ذخیره فایل";
    }
  });
}

async function loadWorkspaceFiles() {
  const treeContainer = document.getElementById("workspace-file-tree");
  treeContainer.innerHTML = "<div class='loading-placeholder'>در حال بارگذاری لیست فایل‌ها...</div>";

  try {
    const res = await fetch("/api/workspace/files");
    const data = await res.json();
    treeContainer.innerHTML = "";

    if (!data.files || data.files.length === 0) {
      treeContainer.innerHTML = "<div class='loading-placeholder'>هیچ فایلی در فضای کاری یافت نشد.</div>";
      return;
    }

    data.files.forEach(f => {
      const item = document.createElement("div");
      item.className = "file-tree-item";
      item.textContent = f.path;
      item.addEventListener("click", () => openWorkspaceFile(f.path));
      treeContainer.appendChild(item);
    });
  } catch (err) {
    treeContainer.innerHTML = `<div class='loading-placeholder'>خطا در خواندن فایل‌ها: ${err.message}</div>`;
  }
}

async function openWorkspaceFile(path) {
  currentOpenedFilePath = path;
  document.getElementById("active-file-path").textContent = path;
  const editor = document.getElementById("file-editor-content");
  const btnSave = document.getElementById("btn-save-file");

  try {
    const res = await fetch(`/api/workspace/file/read?path=${encodeURIComponent(path)}`);
    const data = await res.json();
    editor.value = data.content || "";
    btnSave.disabled = false;
  } catch (err) {
    editor.value = "خطا در بارگذاری فایل: " + err.message;
    btnSave.disabled = true;
  }
}

// =========================================================================
// PROVIDER & SETTINGS SUBSYSTEM
// =========================================================================
function setupProviderSettings() {
  const form = document.getElementById("form-freetoken-config");
  const btnToggleKey = document.getElementById("btn-toggle-key-visibility");
  const keyInput = document.getElementById("ft-api-key");
  const btnTest = document.getElementById("btn-test-provider");

  btnToggleKey.addEventListener("click", () => {
    if (keyInput.type === "password") {
      keyInput.type = "text";
      btnToggleKey.textContent = "مخفی";
    } else {
      keyInput.type = "password";
      btnToggleKey.textContent = "نمایش";
    }
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const baseUrl = document.getElementById("ft-base-url").value.trim();
    const apiKey = keyInput.value.trim();
    const preferredModel = document.getElementById("ft-preferred-model").value;

    try {
      const res = await fetch("/api/providers/freetoken/save", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ base_url: baseUrl, api_key: apiKey, preferred_model: preferredModel })
      });
      const data = await res.json();
      alert(data.message || "تنظیمات ذخیره شد.");
      loadProviderSettings();
    } catch (err) {
      alert("خطا در ذخیره تنظیمات: " + err.message);
    }
  });

  btnTest.addEventListener("click", async () => {
    const resultBox = document.getElementById("provider-test-result-box");
    resultBox.classList.remove("hidden");
    resultBox.textContent = "در حال ارسال پروب تست اتصال به FreeToken...";

    const baseUrl = document.getElementById("ft-base-url").value.trim();
    const apiKey = keyInput.value.trim();

    try {
      const res = await fetch("/api/providers/freetoken/test", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ base_url: baseUrl, api_key: apiKey })
      });
      const data = await res.json();
      resultBox.textContent = JSON.stringify(data, null, 2);
    } catch (err) {
      resultBox.textContent = "خطا در تست پرووایدر: " + err.message;
    }
  });
}

async function loadProviderSettings() {
  try {
    const res = await fetch("/api/providers/freetoken/status");
    const data = await res.json();

    const urlInput = document.getElementById("ft-base-url");
    const stateTag = document.getElementById("provider-state-tag");

    if (data.base_url) urlInput.value = data.base_url;

    stateTag.textContent = data.state;
    if (data.state === "CONFIGURED") {
      stateTag.className = "badge-tag tag-avail";
    } else {
      stateTag.className = "badge-tag tag-muted";
    }
  } catch (err) {
    console.error("Provider settings error:", err);
  }
}
