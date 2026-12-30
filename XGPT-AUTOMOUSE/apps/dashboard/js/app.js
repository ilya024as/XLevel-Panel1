document.addEventListener("DOMContentLoaded", () => {
  // Navigation
  const tabs = document.querySelectorAll(".nav-tab");
  const panels = document.querySelectorAll(".tab-panel");

  tabs.forEach(tab => {
    tab.addEventListener("click", () => {
      tabs.forEach(t => t.classList.remove("active"));
      panels.forEach(p => p.classList.remove("active"));

      tab.classList.add("active");
      const target = tab.dataset.tab;
      document.getElementById(`panel-${target}`).classList.add("active");

      if (target === "capabilities") loadCapabilities();
      if (target === "upgrades") loadUpgrades();
    });
  });

  // Load Greeting
  fetchGreeting();

  // Chat Form
  const chatForm = document.getElementById("chat-form");
  const chatInput = document.getElementById("chat-input");
  const chatMessages = document.getElementById("chat-messages");

  chatForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = chatInput.value.trim();
    if (!text) return;

    appendMessage("user", text);
    chatInput.value = "";

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: jsonBody({ message: text })
      });
      const data = await res.json();
      appendMessage("assistant", data.reply || "پاسخی دریافت نشد.");
    } catch (err) {
      appendMessage("assistant", "خطا در برقراری ارتباط با سرور محلی: " + err.message);
    }
  });

  // Probe Run button
  document.getElementById("btn-probe").addEventListener("click", async () => {
    const btn = document.getElementById("btn-probe");
    btn.disabled = true;
    btn.querySelector(".btn-label").textContent = "در حال تست...";

    try {
      await fetch("/api/probes/run", { method: "POST" });
      await fetchGreeting();
      loadCapabilities();
    } catch (e) {
      alert("خطا در اجرای پروب‌ها: " + e.message);
    } finally {
      btn.disabled = false;
      btn.querySelector(".btn-label").textContent = "تست قابلیت‌ها";
    }
  });

  // Terminal Execution
  const termForm = document.getElementById("terminal-form");
  const termInput = document.getElementById("term-input");
  const termScreen = document.getElementById("terminal-screen");

  termForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const cmd = termInput.value.trim();
    if (!cmd) return;

    termScreen.textContent += `$ ${cmd}\n`;
    termInput.value = "";

    try {
      const res = await fetch("/api/terminal/exec", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: jsonBody({ command: cmd })
      });
      const data = await res.json();
      if (data.stdout) termScreen.textContent += data.stdout + "\n";
      if (data.stderr) termScreen.textContent += `[stderr] ${data.stderr}\n`;
      if (data.status === "APPROVAL_REQUIRED") {
        termScreen.textContent += `[نیاز به تأیید] ${data.message} (شناسه: ${data.approval_id})\n`;
      }
    } catch (err) {
      termScreen.textContent += `[خطا]: ${err.message}\n`;
    }
    termScreen.scrollTop = termScreen.scrollHeight;
  });

  document.getElementById("btn-clear-term").addEventListener("click", () => {
    termScreen.textContent = "";
  });
});

function jsonBody(obj) {
  return JSON.stringify(obj);
}

function appendMessage(role, text) {
  const feed = document.getElementById("chat-messages");
  const row = document.createElement("div");
  row.className = `msg-row msg-${role}`;

  const bubble = document.createElement("div");
  bubble.className = "msg-bubble";
  bubble.textContent = text;

  row.appendChild(bubble);
  feed.appendChild(row);
  feed.scrollTop = feed.scrollHeight;
}

async function fetchGreeting() {
  const el = document.getElementById("greeting-text");
  try {
    const res = await fetch("/api/greeting");
    const data = await res.json();
    el.textContent = data.greeting || "خوش آمدید به XGPT AUTOMOUSE.";
  } catch (err) {
    el.textContent = "خطا در دریافت وضعیت آغازین: " + err.message;
  }
}

async function loadCapabilities() {
  const list = document.getElementById("capabilities-list");
  list.innerHTML = "<p>در حال بارگذاری وضعیت قابلیت‌ها...</p>";

  try {
    const res = await fetch("/api/capabilities");
    const data = await res.json();
    list.innerHTML = "";

    data.capabilities.forEach(cap => {
      const card = document.createElement("div");
      card.className = "cap-card";

      const stateBadge = `<span class="cap-badge badge-${cap.state}">${cap.state}</span>`;
      const detail = cap.test_result?.detail || "تستی ثبت نشده است";

      card.innerHTML = `
        <div class="cap-header">
          <span class="cap-title">${cap.name}</span>
          ${stateBadge}
        </div>
        <div class="cap-desc">${cap.description}</div>
        <div class="cap-detail">${detail}</div>
      `;
      list.appendChild(card);
    });
  } catch (err) {
    list.innerHTML = `<p class="error">خطا در دریافت لیست قابلیت‌ها: ${err.message}</p>`;
  }
}

async function loadUpgrades() {
  const list = document.getElementById("upgrades-list");
  list.innerHTML = "<p>در حال بررسی شواهد و پیشنهادهای ارتقا...</p>";

  try {
    const res = await fetch("/api/upgrades");
    const data = await res.json();
    list.innerHTML = "";

    if (!data.recommendations || data.recommendations.length === 0) {
      list.innerHTML = "<p>هیچ ارتقای ضروری شناسایی نشد. سیستم در وضعیت پایدار است.</p>";
      return;
    }

    data.recommendations.forEach(r => {
      const card = document.createElement("div");
      card.className = "cap-card";
      card.innerHTML = `
        <div class="cap-header">
          <span class="cap-title">${r.title}</span>
          <span class="cap-badge badge-AVAILABLE_WITH_LIMITATIONS">ریسک: ${r.risk}</span>
        </div>
        <div class="cap-desc"><strong>مسأله:</strong> ${r.problem}</div>
        <div class="cap-detail"><strong>ارتقای پیشنهادی:</strong> ${r.proposed_upgrade}</div>
        <div class="cap-desc" style="font-size:12px;color:#81c784;"><strong>بهبود:</strong> ${r.expected_improvement}</div>
      `;
      list.appendChild(card);
    });
  } catch (err) {
    list.innerHTML = `<p class="error">خطا در دریافت پیشنهادها: ${err.message}</p>`;
  }
}
