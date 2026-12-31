import { presentedFrames } from "./playback.js";
import { imageUnchanged } from "./cameras.js";
import { age, finite, setText } from "./ui.js";
import { weatherPeriod } from "./weather.js";

const timezone = "America/Los_Angeles";
const localDay = new Intl.DateTimeFormat("en-CA", { timeZone: timezone, year: "numeric", month: "2-digit", day: "2-digit" });
const localHour = new Intl.DateTimeFormat("en-US", { timeZone: timezone, hour: "numeric", hourCycle: "h23" });
const localTime = new Intl.DateTimeFormat("en-US", { timeZone: timezone, hour: "numeric", minute: "2-digit" });
const el = id => document.getElementById(id);
const dimKey = "kiosk.dimOvernight";
let dashboard, offline, lastDay, metricsTimer, videoTimer, report, previousFrames;

export function sunTimes(now) {
  // Search for transitions in the same solar model used by the artwork.
  // 10, 20 and 32 UTC hours from Portland's date are night, noon and night
  // in Portland under both standard and daylight time.
  const parts = Object.fromEntries(localDay.formatToParts(now).map(({ type, value }) => [type, value]));
  const date = Date.UTC(+parts.year, +parts.month - 1, +parts.day);
  function transition(start, end) {
    let left = date + start * 3600000, right = date + end * 3600000;
    const period = weatherPeriod(left);
    while (right - left > 1000) {
      const mid = Math.floor((left + right) / 2);
      if (weatherPeriod(mid) === period) left = mid;
      else right = mid;
    }
    return Math.round(right / 60000) * 60000;
  }
  return { sunrise: transition(10, 20), sunset: transition(20, 32) };
}

export function nightHours(now) {
  const hour = Number(localHour.format(now));
  return hour >= 22 || hour < 6;
}

export function trend(value, unit) {
  if (!finite(value)) return "";
  if (value === 0) return "Steady · 1 hr";
  return (value > 0 ? "↑ " : "↓ ") + Math.abs(value) + unit + " · 1 hr";
}

export function readingSummary(weather) {
  const result = [];
  const high = weather.temperature_high_24h_f, low = weather.temperature_low_24h_f;
  if (finite(high) && finite(low)) result.push("24h high " + high + "° · low " + low + "°");
  if (finite(weather.temperature_f) && finite(weather.dewpoint_f)) {
    result.push("Spread " + (weather.temperature_f - weather.dewpoint_f) + "°F");
  }
  return result.join("  ·  ");
}

function renderReadings() {
  const weather = dashboard?.weather || {};
  for (const [name, value, unit] of [
    ["temperature", weather.temperature_change_1h_f, "°"],
    ["humidity", weather.humidity_change_1h_pct, " pp"],
    ["dew-point", weather.dewpoint_change_1h_f, "°"],
  ]) {
    const node = el(name + "-trend");
    const label = offline || weather.stale ? "" : trend(value, unit);
    node.hidden = !label;
    node.title = "Change over about one hour at this station" + (name === "humidity" ? " in percentage points" : "");
    setText(node, label);
  }
  const line = el("weather-range");
  const range = readingSummary(weather);
  line.hidden = !range;
  setText(line, range);
  line.title = "Temperature extremes from " + (weather.history_samples_24h || 0)
    + " readings at this station in the last 24 hours. Spread is air temperature minus dew point.";
}

export function duration(seconds) {
  if (!finite(seconds)) return "—";
  const d = Math.floor(seconds / 86400), h = Math.floor(seconds / 3600) % 24, m = Math.floor(seconds / 60) % 60;
  return d ? d + "d " + h + "h" : h ? h + "h " + m + "m" : m + " min";
}

export function powerStatus(flags) {
  if (!finite(flags)) return "Unavailable";
  const active = [];
  if (flags & 1) active.push("Low voltage");
  if (flags & 2) active.push("Clock capped");
  if (flags & 4) active.push("Throttled");
  if (flags & 8) active.push("Thermal limit");
  if (active.length) return active.join(", ");
  return flags >>> 16 ? "OK now · past warning" : "Normal";
}

export function storageLabel(usage) {
  if (!usage || !finite(usage.remaining_bytes) || !usage.limit_bytes) return "Storage unavailable";
  const free = Math.floor(usage.remaining_bytes / 1048576);
  const total = Math.round(usage.limit_bytes / 1048576);
  const prefix = !usage.remaining_bytes ? "Archive full" : (free || "<1") + " MiB free";
  return prefix + " of " + total + " MiB";
}

async function readJson(path) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 8000);
  try {
    const response = await fetch(path, { cache: "no-store", signal: controller.signal });
    if (response.ok) return await response.json();
  } catch { /* The rest of the dashboard remains usable. */ }
  finally { clearTimeout(timer); }
  return null;
}

async function gallerySpace() {
  const meter = el("storage-level"), label = el("gallery-space");
  meter.hidden = true;
  setText(label, "Checking storage…");
  const usage = await readJson("/api/storage");
  setText(label, storageLabel(usage));
  if (usage?.limit_bytes) {
    meter.hidden = false;
    meter.value = Math.min(100, 100 * usage.used_bytes / usage.limit_bytes);
    meter.high = 90;
    meter.optimum = 0;
    label.classList.toggle("attention", meter.value >= 90);
  }
}

function row(list, label, text, attention = false) {
  const term = document.createElement("dt"), detail = document.createElement("dd");
  term.textContent = label;
  detail.textContent = text;
  detail.classList.toggle("attention", attention);
  list.append(term, detail);
  return detail;
}

function updateVideo() {
  const video = el("live-video"), frames = presentedFrames(video);
  const now = performance.now(), playing = video.dataset.playbackState === "live";
  let status = el("live-status").textContent || "Unavailable";
  if (playing && finite(frames) && previousFrames?.src === video.currentSrc && frames >= previousFrames.count) {
    const fps = (frames - previousFrames.count) * 1000 / Math.max(1, now - previousFrames.at);
    status += " · " + fps.toFixed(1) + " fps";
  }
  previousFrames = playing && finite(frames) ? { count: frames, at: now, src: video.currentSrc } : null;
  setText(el("diag-video"), dashboard?.live_camera ? status : "Disabled");
  el("diag-video").classList.toggle("attention", Boolean(dashboard?.live_camera && !playing));
}

export function sourceStatus(source, disconnected, camera = false) {
  if (!source?.available || source.display_unavailable) return ["Unavailable", true];
  const delayed = disconnected || source.stale || source.error;
  const unchanged = camera && imageUnchanged(source);
  const when = camera ? source.display_changed_at || source.last_changed_at : source.observed_at || source.last_fetched_at;
  const prefix = delayed ? "Delayed · " : unchanged ? "Unchanged · " : source.fallback_active ? "Fallback · " : "";
  return [prefix + (age(when) || "Age unknown"), Boolean(prefix)];
}

function displaySources() {
  const sources = el("diag-sources"), photos = el("diag-cameras");
  sources.replaceChildren();
  photos.replaceChildren();
  const weather = dashboard?.weather;
  row(sources, weather?.station_label || "Observations", ...sourceStatus(weather, offline));
  row(sources, "Airport sky", ...sourceStatus(dashboard?.conditions, offline));
  row(sources, "NWS alert check", ...sourceStatus(dashboard?.alerts, offline));
  for (const camera of dashboard?.cameras || []) {
    const detail = row(photos, camera.name, ...sourceStatus(camera, offline, true));
    detail.title = "Last successful check " + (age(camera.last_fetched_at) || "unknown") + ". Age reflects a change in the displayed photo.";
  }
  setText(el("diag-summary"), offline ? "Dashboard offline · showing last known reports"
    : "Dashboard online · server uptime " + duration(dashboard?.system?.uptime_seconds));
}

function displayMachine() {
  const machine = report?.machine;
  setText(el("diag-cpu"), finite(machine?.cpu_c) ? machine.cpu_c + " °C" : "—");
  setText(el("diag-memory"), finite(machine?.available_mib) ? machine.available_mib + " MiB" : "—");
  setText(el("diag-uptime"), duration(machine?.uptime_seconds));
  setText(el("diag-power"), powerStatus(machine?.throttle_flags));
  el("diag-power").classList.toggle("attention", Boolean(machine?.throttle_flags));
  const network = el("diag-network");
  network.replaceChildren();
  const net = machine?.network;
  row(network, "DNS lookup", !report ? "Checking…" : !net ? "Unknown" : net.dns ? "Resolved" : "Failed", net?.dns === false);
  row(network, "Internet · NWS", !report ? "Checking…" : net?.connected == null ? "Unconfirmed"
    : net.connected ? "Reachable" : "Unreachable", net?.connected === false);
  row(network, "Live stream", "Checking…").id = "diag-video";
  row(network, "Snapshots", !report ? "Checking…" : storageLabel(report.storage));
  updateVideo();
}

let requestId = 0;
async function readMachine() {
  const id = ++requestId;
  const [machine, storage] = await Promise.all([readJson("/api/diagnostics"), readJson("/api/storage")]);
  if (id !== requestId || !el("diagnostics").open) return;
  report = { machine, storage };
  displayMachine();
}

function openDiagnostics() {
  const dialog = el("diagnostics");
  if (dialog.open || document.querySelector("dialog[open]")) return;
  dialog.showModal();
  previousFrames = report = null;
  displaySources();
  displayMachine();
  readMachine();
  metricsTimer = setInterval(readMachine, 60000);
  videoTimer = setInterval(updateVideo, 2000);
}

function dim(now) {
  document.body.classList.toggle("dimmed", el("dim-overnight").checked && nightHours(now));
}

function setup() {
  el("open-gallery").addEventListener("click", gallerySpace);
  el("open-diagnostics").addEventListener("click", openDiagnostics);
  el("close-diagnostics").addEventListener("click", () => el("diagnostics").close());
  el("diagnostics").addEventListener("close", () => {
    requestId++;
    clearInterval(metricsTimer);
    clearInterval(videoTimer);
    el("open-diagnostics").focus({ preventScroll: true });
  });
  document.addEventListener("keydown", event => {
    if (event.defaultPrevented || event.repeat || event.ctrlKey || event.altKey || event.metaKey || event.shiftKey
        || event.key?.toLowerCase() !== "d" || event.target?.isContentEditable
        || event.target?.closest?.("input:not([type=checkbox]),textarea,select,[role=textbox]")) return;
    if (el("diagnostics").open) el("diagnostics").close();
    else openDiagnostics();
  });
  const setting = el("dim-overnight");
  try { setting.checked = localStorage.getItem(dimKey) === "true"; } catch { /* Optional browser storage. */ }
  setting.addEventListener("change", () => {
    try { localStorage.setItem(dimKey, String(setting.checked)); } catch { /* Session-only setting. */ }
    dim(Date.now());
  });
}

export function updateInsights(data, disconnected, now = Date.now()) {
  dashboard = data;
  offline = disconnected;
  const day = localDay.format(now);
  if (day !== lastDay) {
    lastDay = day;
    const times = sunTimes(now);
    setText(el("sunrise"), localTime.format(times.sunrise));
    setText(el("sunset"), localTime.format(times.sunset));
  }
  dim(now);
  renderReadings();
  if (el("diagnostics").open) displaySources();
}

if (typeof document !== "undefined") setup();
