import { finite, setText } from "./ui.js";

const POLL_MS = 15000;
const MAX_BUSY_MS = 90000;

export function sourcesNeedRefresh(dashboard, includeFallback = true) {
  if (!dashboard) return false;
  const weather = dashboard.weather;
  const sources = [...dashboard.cameras, weather, dashboard.alerts];
  if (dashboard.conditions) sources.push(dashboard.conditions);
  return sources.some(source => !source?.available || source.stale || source.error)
    || [weather?.temperature_f, weather?.relative_humidity_percent, weather?.dewpoint_f].some(value => !finite(value))
    || Boolean(includeFallback && weather?.fallback_active);
}

export function createRefresh({
  state, el, render, syncLiveConfig, setTimezone, clock = Date.now, fetch = globalThis.fetch,
  setTimeout = globalThis.setTimeout, clearTimeout = globalThis.clearTimeout,
}) {
  const refresh = {
    requesting: false, awaiting: false, completed: false, requestedAt: null, startedAt: 0,
    cooldownUntil: 0, message: "", warning: false,
  };
  let pollTimer = null;
  let pollInFlight = false;
  let observedRequest = null;
  let observedAt = null;

  // A cached in_progress flag is not evidence that the server is still working.
  // Time even requests from another tab locally to avoid client/server clock skew.
  function backendBusy() {
    const backend = state.dashboard?.refresh;
    if (!backend?.in_progress || state.offline) return false;
    return clock() - (refresh.requestedAt && backend.requested_at === refresh.requestedAt
      ? refresh.startedAt : observedAt ?? clock()) <= MAX_BUSY_MS;
  }

  function renderRefresh() {
    const backend = state.dashboard?.refresh;
    if (!backend?.in_progress) {
      observedAt = null;
      observedRequest = null;
    } else if (observedAt === null || backend.requested_at !== observedRequest) {
      observedAt = clock();
      observedRequest = backend.requested_at;
    }
    if (!state.offline && refresh.requestedAt && backend && !backend.in_progress
        && Date.parse(backend.completed_at) >= Date.parse(refresh.requestedAt)) {
      refresh.awaiting = false;
      refresh.requestedAt = null;
      refresh.completed = true;
    }
    if (refresh.awaiting && clock() - refresh.startedAt > MAX_BUSY_MS) {
      refresh.awaiting = false;
      refresh.warning = true;
      refresh.message = "Sources are still reconnecting · checking automatically";
    }
    const busy = refresh.requesting || (!state.offline && refresh.awaiting) || backendBusy();
    if (!busy && refresh.completed) {
      refresh.warning = state.offline || sourcesNeedRefresh(state.dashboard);
      const fallbackOnly = state.dashboard?.weather?.fallback_active && !sourcesNeedRefresh(state.dashboard, false);
      refresh.message = state.offline ? "Dashboard reconnecting · checking automatically"
        : fallbackOnly ? "Using PDX fallback · retrying Fremont Bridge automatically"
        : refresh.warning ? "Some sources still unavailable · retrying automatically" : "Sources checked · up to date";
    }
    const remaining = Math.max(0, Math.ceil((refresh.cooldownUntil - clock()) / 1000));
    const disconnected = state.offline && (refresh.awaiting || backend?.in_progress);
    const unconfirmed = disconnected || (backend?.in_progress && !busy);
    const button = el("refresh-sources");
    button.disabled = busy || refresh.awaiting || remaining > 0;
    button.setAttribute("aria-busy", String(busy));
    setText(el("refresh-label"), busy ? "Refreshing…" : remaining ? `Refresh (${remaining}s)` : "Refresh");
    setText(el("refresh-status"), busy ? "Checking weather and camera photos…"
      : disconnected ? "Dashboard reconnecting · checking automatically"
      : unconfirmed ? "Source check delayed · checking automatically" : refresh.message);
    el("refresh-status").dataset.state = (unconfirmed || refresh.warning) && !busy ? "warning" : "ready";
  }

  function tickRefresh() {
    if (refresh.awaiting || state.dashboard?.refresh?.in_progress || refresh.cooldownUntil) {
      renderRefresh();
      if (clock() >= refresh.cooldownUntil) refresh.cooldownUntil = 0;
    }
  }

  function schedulePoll(delay = POLL_MS) {
    clearTimeout(pollTimer);
    pollTimer = setTimeout(poll, delay);
  }
  async function requestSourceRefresh(automatic = false) {
    if (refresh.requesting || refresh.awaiting || backendBusy() || clock() < refresh.cooldownUntil) return;
    if (automatic && !sourcesNeedRefresh(state.dashboard)) return;
    refresh.requesting = true;
    refresh.completed = false;
    refresh.requestedAt = null;
    refresh.startedAt = clock();
    refresh.message = "";
    refresh.warning = false;
    renderRefresh();
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 9000);
    try {
      const response = await fetch("/api/refresh", {
        method: "POST", mode: "same-origin", cache: "no-store", headers: { "X-Kiosk-Refresh": "1" }, signal: controller.signal,
      });
      const result = await response.json();
      if (response.status === 429) {
        const wait = Math.min(300, Math.max(1, Number(result.retry_after_seconds) || 30));
        refresh.cooldownUntil = clock() + wait * 1000;
        refresh.message = "Refresh was just requested · please wait";
      } else {
        if (response.status !== 202 || !result.accepted || !Number.isFinite(Date.parse(result.requested_at))) throw new Error("Refresh was not accepted");
        refresh.awaiting = true;
        refresh.requestedAt = result.requested_at;
        refresh.cooldownUntil = clock() + Math.min(300, Math.max(1, Number(result.cooldown_seconds) || 30)) * 1000;
      }
      schedulePoll(0);
    } catch (_) {
      refresh.warning = true;
      refresh.message = "Could not request refresh · try again";
      refresh.cooldownUntil = clock() + 5000;
    } finally {
      clearTimeout(timeout);
      refresh.requesting = false;
      renderRefresh();
    }
  }
  function refreshShortcut(event) {
    if (event.target?.closest?.("dialog[open]") || el("snapshot-gallery")?.open) return;
    if (event.defaultPrevented || event.repeat || event.ctrlKey || event.altKey || event.metaKey || event.shiftKey || event.key?.toLowerCase() !== "r") return;
    const target = event.target;
    if (target?.isContentEditable || target?.closest?.("input, textarea, select, [contenteditable], [role=textbox]")) return;
    event.preventDefault();
    requestSourceRefresh();
  }
  function recoverSources() {
    schedulePoll(0);
    requestSourceRefresh(true);
  }

  function connect(document = globalThis.document, window = globalThis.window) {
    el("refresh-sources").addEventListener("click", () => requestSourceRefresh());
    document.addEventListener("keydown", refreshShortcut);
    window.addEventListener("online", recoverSources);
  }

  async function poll() {
    if (pollInFlight) return;
    clearTimeout(pollTimer);
    pollInFlight = true;
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 9000);
    try {
      const response = await fetch("/api/dashboard", { cache: "no-store", signal: controller.signal });
      if (!response.ok) throw new Error(`Dashboard request failed (${response.status})`);
      const dashboard = await response.json();
      if (!dashboard || typeof dashboard !== "object" || !Array.isArray(dashboard.cameras)) throw new Error("Invalid dashboard response");
      state.dashboard = dashboard;
      const configured = dashboard.cameras.filter(camera => camera && typeof camera.id === "string");
      state.configuredCameras = configured;
      state.offline = false;
      syncLiveConfig(dashboard.live_camera);
      setTimezone(dashboard.location?.timezone || "America/Los_Angeles");
    } catch (_) { state.offline = true; }
    finally {
      clearTimeout(timeout);
      pollInFlight = false;
      try {
        renderRefresh();
        render();
      } finally {
        const fast = !state.offline && (refresh.awaiting || backendBusy());
        schedulePoll(fast ? 1000 : POLL_MS);
      }
    }
  }

  return { refresh, renderRefresh, tickRefresh, requestSourceRefresh, refreshShortcut, recoverSources, connect, poll };
}
