const link = document.getElementById("open-bot");
const user = (window.LEADFLOW_BOT || "YourBotUsername").replace(/^@/, "");
link.href = `https://t.me/${user}`;
if (user === "YourBotUsername") {
  link.addEventListener("click", (e) => {
    e.preventDefault();
    alert("Сначала создайте бота в BotFather и пропишите username в site/config.js");
  });
}
