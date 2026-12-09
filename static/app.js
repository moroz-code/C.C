const el = (id) => document.getElementById(id);
const loginScreen = el("login-screen");
const chatScreen = el("chat-screen");
const chatView = el("chat-view");
const memoryView = el("memory-view");
const messagesBox = el("messages");
const chatForm = el("chat-form");
const input = el("message-input");
const sendButton = el("send-button");
const characterOrb = document.querySelector(".character-orb");

function setCharacterState(state) {
  if (!characterOrb) return;
  characterOrb.dataset.state = state;
  characterOrb.classList.toggle("is-thinking", state === "thinking");
  characterOrb.classList.toggle("is-speaking", state === "speaking");
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    credentials: "same-origin",
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    if (response.status === 401 && path !== "/api/login") showLogin();
    throw new Error(data.detail || "Не удалось выполнить запрос.");
  }
  return data;
}

function showLogin() {
  chatScreen.classList.add("hidden");
  loginScreen.classList.remove("hidden");
  el("password").focus();
}

function showChat() {
  loginScreen.classList.add("hidden");
  chatScreen.classList.remove("hidden");
  memoryView.classList.add("hidden");
  chatView.classList.remove("hidden");
  input.focus();
}

function addMessage(role, content, time = "", options = {}) {
  const item = document.createElement("article");
  item.className = "message " + (role === "user" ? "from-user" : "from-cc");
  if (options.typing) item.classList.add("message--typing");
  const label = document.createElement("div");
  label.className = "message-label";
  label.textContent = role === "user" ? "ТЫ" : "C.C.";
  const text = document.createElement("div");
  text.className = "message-content";
  if (options.typing) {
    text.innerHTML = '<span class="typing-dots" aria-label="C.C. печатает"><i></i><i></i><i></i></span>';
  } else {
    text.textContent = content;
  }
  const stamp = document.createElement("div");
  stamp.className = "message-time";
  stamp.textContent = time ? new Date(time + "Z").toLocaleTimeString("ru-RU", { hour: "2-digit", minute: "2-digit" }) : "";
  item.append(label, text, stamp);
  messagesBox.append(item);
  messagesBox.scrollTop = messagesBox.scrollHeight;
  return item;
}

async function loadHistory() {
  const data = await api("/api/history");
  messagesBox.replaceChildren();
  data.messages.forEach((m) => addMessage(m.role, m.content, m.created_at));
  if (!data.messages.length) {
    addMessage("assistant", "Ты всё-таки пришёл. Садись. Только не жди, что я буду развлекать тебя каждую секунду.");
  }
}

async function loadMemories() {
  const data = await api("/api/memories");
  const list = el("memory-list");
  list.replaceChildren();
  if (!data.memories.length) {
    const empty = document.createElement("p");
    empty.className = "empty-state";
    empty.textContent = "Пока ничего не сохранено. В чате напиши: «запомни: ...»";
    list.append(empty);
    return;
  }
  data.memories.forEach((memory) => {
    const card = document.createElement("div");
    card.className = "memory-card";
    const content = document.createElement("p");
    content.textContent = memory.content;
    const remove = document.createElement("button");
    remove.className = "remove-memory";
    remove.type = "button";
    remove.textContent = "Удалить";
    remove.addEventListener("click", async () => {
      try {
        await api("/api/memories/" + memory.id, { method: "DELETE" });
        await loadMemories();
      } catch (error) {
        alert(error.message);
      }
    });
    card.append(content, remove);
    list.append(card);
  });
}

el("login-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  el("login-error").textContent = "";
  try {
    await api("/api/login", { method: "POST", body: JSON.stringify({ password: el("password").value }) });
    el("password").value = "";
    showChat();
    await loadHistory();
  } catch (error) {
    el("login-error").textContent = error.message;
  }
});

chatForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = input.value.trim();
  if (!message || sendButton.disabled) return;
  input.value = "";
  input.style.height = "auto";
  addMessage("user", message);
  const typing = addMessage("assistant", "", "", { typing: true });
  sendButton.disabled = true;
  setCharacterState("thinking");
  el("chat-error").textContent = "";
  try {
    const data = await api("/api/chat", { method: "POST", body: JSON.stringify({ message }) });
    typing.classList.remove("message--typing");
    typing.querySelector(".message-content").textContent = data.reply;
    setCharacterState("speaking");
    window.setTimeout(() => setCharacterState("idle"), 1500);
  } catch (error) {
    typing.remove();
    setCharacterState("idle");
    el("chat-error").textContent = error.message;
  } finally {
    sendButton.disabled = false;
    input.focus();
    messagesBox.scrollTop = messagesBox.scrollHeight;
  }
});

input.addEventListener("input", () => {
  input.style.height = "auto";
  input.style.height = Math.min(input.scrollHeight, 140) + "px";
});
input.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    chatForm.requestSubmit();
  }
});

el("memory-tab").addEventListener("click", async () => {
  chatView.classList.add("hidden");
  memoryView.classList.remove("hidden");
  await loadMemories();
});
el("back-chat").addEventListener("click", () => {
  memoryView.classList.add("hidden");
  chatView.classList.remove("hidden");
});
el("logout-button").addEventListener("click", async () => {
  try { await api("/api/logout", { method: "POST" }); } catch (_) {}
  showLogin();
});

(async function init() {
  try {
    const status = await api("/api/status");
    if (status.authenticated) {
      showChat();
      await loadHistory();
    } else {
      showLogin();
    }
  } catch (_) {
    showLogin();
  }
})();

if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => navigator.serviceWorker.register("/static/sw.js").catch(() => {}));
}
