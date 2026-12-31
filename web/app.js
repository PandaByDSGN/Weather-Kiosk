import { setText } from "./ui.js";
import { createWeather } from "./weather.js";
import { createRefresh } from "./refresh.js";
import { createPlayback } from "./playback.js";
import { cameraFields, createCameras, createSnapshots } from "./cameras.js";
import { createGallery } from "./gallery.js";
import { updateInsights } from "./insights.js";

const el = id => document.getElementById(id);
const cards = [el("hero-camera"), el("secondary-camera-one"), el("secondary-camera-two")];
const cardFields = cards.map(cameraFields);
const video = el("live-video");
const state = {
  dashboard: null, offline: false, configuredCameras: [], cameras: [], activeId: null,
  paused: false, rotationStarted: Date.now(), imageCache: new Map(),
};
const live = {};
const snapshots = createSnapshots({ cardFields, live, video });
const cameras = createCameras({ state, cardFields, live, el, snapshots });
const playback = createPlayback({
  el, video, cards, live, renderCameras: cameras.renderCameras, rotationLabels: cameras.rotationLabels,
});
const weather = createWeather({ state, el });
const refresh = createRefresh({
  state, el, render, syncLiveConfig: playback.syncLiveConfig, setTimezone: weather.setTimezone,
});
createGallery({ el });

function render() {
  cameras.renderCameras();
  weather.renderWeather();
  weather.renderHeaderWeather();
  cameras.syncUnavailableArtwork();
  weather.renderAlerts();
  const connection = el("connection-message");
  connection.dataset.state = state.offline ? "offline" : "ready";
  setText(connection, state.offline ? "RECONNECTING AUTOMATICALLY" : "REFRESHES AUTOMATICALLY");
  updateInsights(state.dashboard, state.offline);
}

const wake = { lock: null, pending: false, retries: 0, retryTimer: null, stableTimer: null };
function retryWakeLock() {
  if (document.visibilityState !== "visible" || wake.retryTimer || wake.retries >= 3) return;
  const delay = [1000, 10000, 30000][wake.retries++];
  wake.retryTimer = setTimeout(() => { wake.retryTimer = null; requestWakeLock(); }, delay);
}
async function requestWakeLock() {
  if (!("wakeLock" in navigator) || document.visibilityState !== "visible" || wake.pending || wake.lock) return;
  wake.pending = true;
  try {
    const lock = await navigator.wakeLock.request("screen");
    wake.lock = lock;
    lock.addEventListener("release", () => {
      if (wake.lock !== lock) return;
      wake.lock = null;
      clearTimeout(wake.stableTimer);
      retryWakeLock();
    });
    // A stable minute resets the bounded retry budget; immediate releases
    // cannot cause an endless loop of wake-lock requests.
    wake.stableTimer = setTimeout(() => { if (wake.lock === lock && !lock.released) wake.retries = 0; }, 60000);
    if (document.visibilityState !== "visible") await lock.release();
  } catch (_) { retryWakeLock(); }
  finally { wake.pending = false; }
}
document.addEventListener("visibilitychange", () => {
  clearTimeout(wake.retryTimer);
  wake.retryTimer = null;
  if (document.visibilityState === "visible") { wake.retries = 0; requestWakeLock(); }
});

el("pause-rotation").addEventListener("click", cameras.toggleRotation);
el("next-camera").addEventListener("click", cameras.nextCamera);
el("select-camera").addEventListener("change", event => cameras.selectCamera(event.target.value));
cardFields.forEach(fields => fields.snapshotButton.addEventListener("click", () => snapshots.saveSnapshot(fields)));
el("open-alerts").addEventListener("click", weather.openAlerts);
el("close-alerts").addEventListener("click", () => el("alert-details").close());
el("weather-background-art").addEventListener("error", weather.headerWeatherImageError);
el("weather-background-art").addEventListener("load", () => {
  const image = el("weather-background-art");
  delete image.dataset.retryAt;
  delete image.dataset.failures;
  cameras.syncUnavailableArtwork();
});
refresh.connect();

weather.setTimezone("America/Los_Angeles");
requestWakeLock();
weather.updateClock();
setInterval(() => {
  weather.updateClock();
  playback.checkLiveProgress();
  cameras.tickRotation();
  refresh.tickRefresh();
}, 1000);
refresh.poll();
