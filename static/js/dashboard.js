const cardContainer = document.getElementById("terminalCards");
const dashboardMeta = document.getElementById("dashboardMeta");

function renderForecastMini(forecast) {
  if (!forecast || !forecast.length) return "";

  const maxWait = Math.max(...forecast.map((item) => item.wait), 1);

  return forecast
    .map((item) => {
      const width = Math.max(8, Math.round((item.wait / maxWait) * 100));

      return `
        <div>
          <div class="mb-1 flex items-center justify-between text-xs">
            <span class="text-slate-300">${item.label}</span>
            <span class="text-slate-400">${item.wait}m</span>
          </div>

          <div class="progress-track">
            <div class="progress-fill" style="width:${width}%"></div>
          </div>
        </div>
      `;
    })
    .join("");
}

async function loadDashboard() {
  const response = await fetch("/api/dashboard/prototype", {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error("Dashboard unavailable");
  }

  const data = await response.json();

  dashboardMeta.textContent = `${data.meta.coverage}. ${data.meta.privacy}`;

  cardContainer.innerHTML = data.terminals
    .map((item, index) => {
      const priorityLabel = index === 0 ? "Highest priority" : "Monitor";

      return `
        <article class="rounded-[2rem] border border-white/10 bg-white/10 p-6 backdrop-blur-xl">
          <div class="flex items-start justify-between gap-4">
            <div>
              <p class="text-sm uppercase tracking-[.22em] text-teal-200">${item.terminal.mode}</p>
              <h2 class="mt-2 text-2xl font-black">${item.terminal.name}</h2>
              <p class="mt-1 text-sm text-slate-400">${item.terminal.area}</p>
            </div>

            <span class="rounded-full bg-white/10 px-3 py-1 text-sm font-semibold text-slate-200">
              ${priorityLabel}
            </span>
          </div>

          <div class="mt-6 grid grid-cols-4 gap-3">
            <div class="mini-stat">
              <span>Queue</span>
              <strong>${item.queue_length}</strong>
            </div>

            <div class="mini-stat">
              <span>Wait</span>
              <strong>${item.estimated_wait_minutes}m</strong>
            </div>

            <div class="mini-stat">
              <span>Trend</span>
              <strong class="text-base">${item.trend}</strong>
            </div>

            <div class="mini-stat">
              <span>Urgency</span>
              <strong>${item.urgency_score}</strong>
            </div>
          </div>

          <div class="mt-5 rounded-3xl border border-white/10 bg-black/20 p-4">
            <p class="text-sm uppercase tracking-[.18em] text-teal-100">Forecast</p>
            <div class="mt-4 space-y-3">
              ${renderForecastMini(item.forecast)}
            </div>
          </div>

          <div class="mt-5 rounded-3xl border border-white/10 bg-black/20 p-4">
            <p class="text-sm uppercase tracking-[.18em] text-amber-100">Recommended response</p>
            <h3 class="mt-2 text-xl font-black">${item.recommendation.title}</h3>
            <p class="mt-2 text-sm leading-6 text-slate-300">${item.recommendation.message}</p>
          </div>
        </article>
      `;
    })
    .join("");
}

loadDashboard().catch(console.error);
setInterval(() => loadDashboard().catch(console.error), 3000);
