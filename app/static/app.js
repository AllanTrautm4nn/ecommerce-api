(async function () {
  const badge = document.getElementById("status-badge");
  const text = document.getElementById("status-text");
  const version = document.getElementById("version");
  try {
    const res = await fetch("/health", { headers: { Accept: "application/json" } });
    const data = await res.json();
    version.textContent = data.version || "–";
    const ok = res.ok && data.status === "ok";
    badge.classList.add(ok ? "ok" : "down");
    text.textContent = ok ? "All systems operational" : "Degraded";
  } catch (err) {
    badge.classList.add("down");
    text.textContent = "Unavailable";
  }
})();
