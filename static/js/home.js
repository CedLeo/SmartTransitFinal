async function loadHome() {
  const res = await fetch('/api/pitx-status', { cache: 'no-store' });
  const data = await res.json();
  document.getElementById('homePeople').textContent = data.prediction.people_smoothed;
  document.getElementById('homeWait').textContent = `${data.prediction.estimated_wait_minutes}m`;
  document.getElementById('homeLevel').textContent = data.prediction.service_level;
  document.getElementById('homeSource').textContent = data.live.source;
  document.getElementById('homeActionTitle').textContent = data.route_suggestion.title;
  document.getElementById('homeActionCopy').textContent = data.route_suggestion.message;
}
loadHome().catch(console.error);
setInterval(loadHome, 2000);
