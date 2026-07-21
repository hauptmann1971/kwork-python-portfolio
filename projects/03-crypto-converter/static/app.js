const form = document.getElementById("form");
const result = document.getElementById("result");
const resultValue = document.getElementById("result-value");
const resultMeta = document.getElementById("result-meta");

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const amount = document.getElementById("amount").value;
  const from = document.getElementById("from").value;
  const to = document.getElementById("to").value;

  result.hidden = false;
  resultValue.textContent = "…";
  resultMeta.textContent = "Считаем";

  try {
    const url = `/api/convert?amount=${encodeURIComponent(amount)}&from=${encodeURIComponent(from)}&to=${encodeURIComponent(to)}`;
    const res = await fetch(url);
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Ошибка");

    const formatted = Number(data.result).toLocaleString("ru-RU", {
      maximumFractionDigits: 8,
    });
    resultValue.textContent = `${formatted} ${data.to.toUpperCase()}`;
    resultMeta.textContent = `Курс: 1 ${data.from} = ${data.rate} ${data.to}`;
  } catch (err) {
    resultValue.textContent = "Ошибка";
    resultMeta.textContent = String(err.message || err);
  }
});
