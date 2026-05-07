const POLL_MS = 1500;

const state = {
  terminals: [],
  activeTerminalId: localStorage.getItem("activeTerminalId") || "pitx",
};

const el = (id) => document.getElementById(id);

async function loadTerminals() {
  try {
    const response = await fetch("/api/terminals", { cache: "no-store" });

    if (!response.ok) {
      throw new Error(`Unable to load terminals: ${response.status}`);
    }

    const data = await response.json();
    state.terminals = data.terminals || [];

    if (state.terminals.length === 0) {
      throw new Error("No terminals returned from API.");
    }

    const activeExists = state.terminals.some(
      (terminal) => terminal.id === state.activeTerminalId,
    );

    if (!activeExists) {
      state.activeTerminalId = state.terminals[0].id;
      localStorage.setItem("activeTerminalId", state.activeTerminalId);
    }

    renderTerminalSwitcher();
    switchTerminal(state.activeTerminalId);
  } catch (error) {
    console.error(error);

    const timestampLabel = el("timestampLabel");
    if (timestampLabel) {
      timestampLabel.textContent =
        "Failed to load terminals. Check Flask terminal logs.";
    }
  }
}

function renderTerminalSwitcher() {
  const switcher = el("terminalSwitcher");

  if (!switcher) {
    console.error("terminalSwitcher element not found.");
    return;
  }

  switcher.innerHTML = state.terminals
    .map((terminal) => {
      const active = terminal.id === state.activeTerminalId;

      return `
        <button
          type="button"
          class="terminal-pill ${active ? "terminal-pill-active" : ""}"
          data-terminal-id="${terminal.id}"
        >
          <span class="block text-left">
            <span class="block text-base font-black">${terminal.name}</span>
            <span class="mt-1 block text-sm opacity-80">${terminal.area}</span>
            <span class="mt-2 inline-flex rounded-full bg-black/20 px-3 py-1 text-xs font-semibold">
              ${terminal.mode}
            </span>
          </span>
        </button>
      `;
    })
    .join("");

  switcher.querySelectorAll("[data-terminal-id]").forEach((button) => {
    button.addEventListener("click", () => {
      switchTerminal(button.dataset.terminalId);
    });
  });
}

function switchTerminal(terminalId) {
  if (!terminalId) {
    console.error("No terminalId provided.");
    return;
  }

  state.activeTerminalId = terminalId;
  localStorage.setItem("activeTerminalId", terminalId);

  renderTerminalSwitcher();

  const video = el("terminalVideo");

  if (!video) {
    console.error("terminalVideo element not found.");
    return;
  }

  video.src = `/video_feed/${terminalId}?t=${Date.now()}`;

  const timestampLabel = el("timestampLabel");
  if (timestampLabel) {
    timestampLabel.textContent = "Loading feed";
  }

  refreshTerminalStatus().catch((error) => {
    console.error(error);

    if (timestampLabel) {
      timestampLabel.textContent =
        "Unable to load terminal status. Check Flask logs.";
    }
  });
}

async function refreshTerminalStatus() {
  const response = await fetch(`/api/terminal/${state.activeTerminalId}`, {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(`Unable to load terminal status: ${response.status}`);
  }

  const data = await response.json();

  el("activeTerminalMode").textContent = data.terminal.mode;
  el("terminalName").textContent = data.terminal.name;
  el("terminalArea").textContent =
    `${data.terminal.area} • ${data.terminal.gate}`;
  el("timestampLabel").textContent =
    `${data.live.timestamp_label} • ${data.live.source}`;

  el("waitMinutes").textContent = data.prediction.estimated_wait_minutes;

  el("peopleCount").textContent = data.prediction.people_smoothed;

  el("serviceLevel").textContent = data.prediction.service_level;

  el("queueNote").textContent = data.prediction.queue_note;

  el("routeTitle").textContent = data.route_suggestion.title;

  el("routeMessage").textContent = data.route_suggestion.message;

  el("timeSaved").textContent = data.route_suggestion.time_saved_minutes;

  const trendLabel = el("trendLabel");
  if (trendLabel) {
    trendLabel.textContent = data.prediction.trend || "--";
  }

  renderForecast(data.prediction.forecast);
}

function renderForecast(forecast) {
  const container = el("waitForecast");

  if (!container || !forecast) return;

  const maxWait = Math.max(
    ...forecast.map((item) => item.estimated_wait_minutes),
    1,
  );

  container.innerHTML = forecast
    .map((item) => {
      const width = Math.max(
        8,
        Math.round((item.estimated_wait_minutes / maxWait) * 100),
      );

      return `
        <div class="rounded-2xl border border-white/10 bg-black/20 p-3">
          <div class="mb-2 flex items-center justify-between text-sm">
            <span class="font-semibold text-slate-200">${item.label}</span>
            <span class="text-slate-400">${item.estimated_wait_minutes} mins</span>
          </div>

          <div class="progress-track">
            <div class="progress-fill" style="width: ${width}%"></div>
          </div>

          <p class="mt-2 text-xs text-slate-400">
            ${item.expected_people} expected people
          </p>
        </div>
      `;
    })
    .join("");
}

function recoverVideoFeed() {
  const video = el("terminalVideo");

  if (!video) return;

  video.addEventListener("error", () => {
    console.error("Video feed failed. Retrying...");

    const timestampLabel = el("timestampLabel");
    if (timestampLabel) {
      timestampLabel.textContent = "Video feed failed. Retrying...";
    }

    setTimeout(() => {
      video.src = `/video_feed/${state.activeTerminalId}?t=${Date.now()}`;
    }, 1000);
  });
}

document.addEventListener("DOMContentLoaded", () => {
  recoverVideoFeed();
  loadTerminals();

  setInterval(() => {
    if (state.activeTerminalId) {
      refreshTerminalStatus().catch(console.error);
    }
  }, POLL_MS);
});
