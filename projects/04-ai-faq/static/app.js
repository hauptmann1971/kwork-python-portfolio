const log = document.getElementById("log");
const form = document.getElementById("form");
const input = document.getElementById("input");

function addMsg(text, role, mode) {
  const el = document.createElement("div");
  el.className = `msg ${role}`;
  el.textContent = text;
  if (mode) {
    const m = document.createElement("span");
    m.className = "mode";
    m.textContent = mode === "openai" ? "режим: OpenAI" : "режим: local FAQ";
    el.appendChild(m);
  }
  log.appendChild(el);
  log.scrollTop = log.scrollHeight;
}

async function ask(message) {
  addMsg(message, "user");
  input.value = "";
  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Ошибка");
    addMsg(data.answer, "bot", data.mode);
  } catch (e) {
    addMsg(String(e.message || e), "bot");
  }
}

form.addEventListener("submit", (e) => {
  e.preventDefault();
  const v = input.value.trim();
  if (v) ask(v);
});

document.querySelectorAll(".chips button").forEach((btn) => {
  btn.addEventListener("click", () => ask(btn.dataset.q));
});

addMsg("Спросите про цену, сроки, сервер или парсинг — отвечу как ассистент фрилансера.", "bot", "local-faq");
