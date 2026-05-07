const POLL_MS = 1500;
const el = (id) => document.getElementById(id);

async function refreshEspanaStatus() {
  const response = await fetch("/api/espana-status", { cache: "no-store" });
  const data = await response.json();

  el("waitMinutes").textContent = data.prediction.estimated_wait_minutes;
  el("peopleCount").textContent = data.prediction.people_smoothed;
  el("serviceLevel").textContent = data.prediction.service_level;
  el("queueNote").textContent = data.prediction.queue_note;
}

refreshEspanaStatus();
setInterval(refreshEspanaStatus, POLL_MS);
