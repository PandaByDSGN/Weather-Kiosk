"use strict";

(() => {
  const POLL_MS = 15000;
  const ROTATE_MS = 45000;
  const state = { dashboard: null, cameras: [], activeId: null, paused: false, rotationStarted: Date.now(), offline: false, imageCache: new Map() };
  const el = id => document.getElementById(id);
  const cards = [el("hero-camera"), el("secondary-camera-one"), el("secondary-camera-two")];
  const cardFields = cards.map(card => ({ card, stage: card.querySelector(".camera-stage"), name: card.querySelector(".camera-name"), region: card.querySelector(".camera-region"), checked: card.querySelector(".camera-checked"), status: card.querySelector(".camera-status"), credit: card.querySelector(".camera-credit"), placeholder: card.querySelector(".camera-placeholder span"), placeholderDetail: card.querySelector(".camera-placeholder small") }));
  const video = el("live-video");
  const live = { config: null, hls: null, run: 0, playbackState: "disabled", retryAttempt: 0, retryTimer: null, startedAt: 0, lastProgressAt: 0, lastCurrentTime: 0, stableSince: 0 };
  let clockFormat;
  let dateFormat;
  let observationFormat;
  let currentTimezone;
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

  function rotationLabels() {
    const subject = live.config ? "still-camera rotation" : "camera rotation";
    const label = `${state.paused ? "Resume" : "Pause"} ${subject}`;
    el("pause-rotation").setAttribute("aria-label", label);
    el("pause-rotation").title = label;
    el("next-camera").setAttribute("aria-label", live.config ? "Show next regional cameras" : "Show next camera");
    el("next-camera").title = live.config ? "Show next regional cameras" : "Show next camera";
  }
  function livePlaybackState(value) {
    live.playbackState = value;
    video.dataset.playbackState = value === "playing" ? "live" : value;
    video.hidden = value !== "playing";
    cards[0].dataset.livePlaying = String(value === "playing");
    const badge = el("live-status");
    badge.hidden = !live.config;
    badge.dataset.state = value === "playing" ? "live" : "delayed";
    setText(badge, value === "playing" ? "Live" : value === "unsupported" ? "Live unavailable · camera images" : value === "reconnecting" ? "Reconnecting live view" : "Connecting live view");
  }
  function stopLiveAttempt() {
    live.run++;
    clearTimeout(live.retryTimer);
    live.retryTimer = null;
    const previous = live.hls;
    live.hls = null;
    try { previous?.destroy(); } catch (_) { /* The failed player is discarded. */ }
    video.pause();
    video.removeAttribute("src");
    video.load();
    video.hidden = true;
    live.startedAt = 0;
    live.stableSince = 0;
  }
  function failLive(reason) {
    if (!live.config || !["starting", "playing"].includes(live.playbackState)) return;
    livePlaybackState("reconnecting");
    video.dataset.failureReason = reason;
    stopLiveAttempt();
    const delay = Math.min(120000, 15000 * 2 ** Math.min(live.retryAttempt, 3));
    live.retryAttempt = Math.min(4, live.retryAttempt + 1);
    video.dataset.nextRetryAt = String(Date.now() + delay);
    live.retryTimer = setTimeout(() => { live.retryTimer = null; startLiveAttempt(); }, delay);
    renderCameras();
  }
  function playLive(run) {
    if (run !== live.run || !["starting", "playing"].includes(live.playbackState)) return;
    try {
      const result = video.play();
      result?.catch(() => { if (run === live.run) failLive("Playback could not start"); });
    } catch (_) { if (run === live.run) failLive("Playback could not start"); }
  }
  function startLiveAttempt() {
    if (!live.config) return;
    stopLiveAttempt();
    const run = live.run;
    live.startedAt = Date.now();
    live.lastProgressAt = 0;
    live.lastCurrentTime = 0;
    video.dataset.lastProgressAt = "0";
    video.dataset.nextRetryAt = "0";
    delete video.dataset.failureReason;
    video.muted = true;
    video.defaultMuted = true;
    video.playsInline = true;
    livePlaybackState("starting");
    try {
      if (typeof Hls !== "undefined" && Hls.isSupported()) {
        const player = new Hls({ enableWorker: false, maxBufferLength: 10, backBufferLength: 0, maxMaxBufferLength: 20, maxBufferSize: 8 * 1024 * 1024, manifestLoadingMaxRetry: 1, levelLoadingMaxRetry: 1, fragLoadingMaxRetry: 1 });
        live.hls = player;
        player.on(Hls.Events.ERROR, (_, data) => { if (run === live.run && data?.fatal) failLive("Live stream unavailable"); });
        player.on(Hls.Events.MANIFEST_PARSED, () => playLive(run));
        player.attachMedia(video);
        player.loadSource(live.config.url);
      } else if (video.canPlayType("application/vnd.apple.mpegurl")) {
        video.src = live.config.url;
        playLive(run);
      } else {
        livePlaybackState("unsupported");
      }
    } catch (_) { if (run === live.run) failLive("Live stream unavailable"); }
    renderCameras();
  }
  function syncLiveConfig(camera) {
    const config = camera && typeof camera.url === "string" && /^https?:\/\//i.test(camera.url) ? camera : null;
    const unchanged = live.config?.id === config?.id && live.config?.url === config?.url;
    if (unchanged) { live.config = config; return; }
    livePlaybackState("disabled");
    stopLiveAttempt();
    live.config = config;
    cards[0].dataset.liveConfigured = String(Boolean(config));
    cards[2].dataset.hasControls = String(Boolean(config));
    const controlCard = config ? cards[2] : cards[0];
    controlCard.append(el("rotation-controls"), el("rotation-track"));
    cardFields[0].status.hidden = Boolean(config);
    rotationLabels();
    if (config) startLiveAttempt();
    else { livePlaybackState("disabled"); video.dataset.lastProgressAt = "0"; video.dataset.nextRetryAt = "0"; }
  }
  function checkLiveProgress() {
    if (!["starting", "playing"].includes(live.playbackState)) return;
    const now = Date.now();
    const current = video.currentTime;
    if (Number.isFinite(current) && current < live.lastCurrentTime) live.lastCurrentTime = current;
    if (video.readyState >= 2 && !video.paused && Number.isFinite(current) && current > live.lastCurrentTime + 0.01) {
      live.lastCurrentTime = current;
      live.lastProgressAt = now;
      video.dataset.lastProgressAt = String(now);
      if (live.playbackState !== "playing") {
        live.stableSince = now;
        livePlaybackState("playing");
        renderCameras();
      }
      if (live.stableSince && now - live.stableSince >= 60000) live.retryAttempt = 0;
    }
    if (live.playbackState === "starting" && now - live.startedAt >= 30000) failLive("Live view did not start");
    else if (live.playbackState === "playing" && now - live.lastProgressAt > 15000) failLive("Live view stopped advancing");
  }
  function renderLiveHero() {
    const fields = cardFields[0];
    const camera = live.config;
    fields.card.hidden = false;
    fields.card.dataset.hasImage = "true";
    fields.card.dataset.cameraId = camera.id || "live-camera";
    setText(fields.name, camera.name || "Downtown Portland");
    setText(fields.region, String(camera.region || "Downtown Portland").toUpperCase());
    setText(fields.checked, "Continuous live view");
    setText(fields.credit, camera.attribution || "Camera source");
    const source = camera.source_page;
    fields.credit.hidden = !(typeof source === "string" && /^https?:\/\//i.test(source));
    if (!fields.credit.hidden && fields.credit.getAttribute("href") !== source) fields.credit.setAttribute("href", source);
    fields.card.setAttribute("aria-label", `${camera.name || "Downtown Portland"}; live weather camera`);
    setText(el("hero-view-label"), "DOWNTOWN VIEW");
  }
  // These listeners belong to the one persistent video node, not an attempt.
  video.addEventListener("timeupdate", checkLiveProgress);
  video.addEventListener("canplay", () => playLive(live.run));
  video.addEventListener("error", () => failLive("Live stream unavailable"));
  video.addEventListener("ended", () => failLive("Live stream ended"));

  function setText(node, text) { if (node.textContent !== String(text)) node.textContent = String(text); }
  function validDate(value) { const parsed = value ? new Date(value) : null; return parsed && Number.isFinite(parsed.getTime()) ? parsed : null; }
  function age(value) {
    const date = validDate(value);
    if (!date) return null;
    const seconds = Math.max(0, Math.floor((Date.now() - date.getTime()) / 1000));
    if (seconds < 60) return "just now";
    const minutes = Math.floor(seconds / 60);
    if (minutes < 60) return `${minutes} min ago`;
    const hours = Math.floor(minutes / 60);
    if (hours < 24) return `${hours} hr ago`;
    return `${Math.floor(hours / 24)} days ago`;
  }
  function setTimezone(timezone) {
    if (timezone === currentTimezone) return;
    try {
      clockFormat = new Intl.DateTimeFormat("en-US", { timeZone: timezone, hour: "numeric", minute: "2-digit", hour12: true });
      dateFormat = new Intl.DateTimeFormat("en-US", { timeZone: timezone, weekday: "long", month: "long", day: "numeric" });
      observationFormat = new Intl.DateTimeFormat("en-US", { timeZone: timezone, hour: "numeric", minute: "2-digit", hour12: true });
      currentTimezone = timezone;
    } catch (_) { setTimezone("America/Los_Angeles"); }
  }
  function updateClock() {
    const now = new Date();
    const parts = clockFormat.formatToParts(now);
    const time = parts.filter(part => part.type !== "dayPeriod").map(part => part.value).join("").trim();
    const period = parts.find(part => part.type === "dayPeriod")?.value || "";
    const timeNode = el("clock-time");
    if (timeNode.dataset.minute !== time + period) {
      timeNode.replaceChildren(document.createTextNode(time));
      const suffix = document.createElement("span");
      suffix.className = "clock-period";
      suffix.textContent = period;
      timeNode.append(suffix);
      timeNode.dataset.minute = time + period;
    }
    timeNode.dateTime = now.toISOString();
    setText(el("clock-date"), dateFormat.format(now));
  }
  function imageRecord(camera) {
    let record = state.imageCache.get(camera.id);
    if (!record) {
      record = { image: null, loadedUrl: null, requestedUrl: null, failedUrl: null, retryAt: 0, displayError: false };
      state.imageCache.set(camera.id, record);
    }
    const url = camera.image_url;
    // Images belong to their camera and move between cards. A new fetch only
    // happens when the backend supplies a new versioned image URL.
    if (url && url !== record.loadedUrl && url !== record.requestedUrl && (url !== record.failedUrl || Date.now() >= record.retryAt)) {
      record.requestedUrl = url;
      const image = new Image();
      image.alt = `${camera.name || "Regional camera"} weather camera`;
      image.decoding = "async";
      image.onload = () => {
        if (record.requestedUrl !== url) return;
        record.image = image;
        record.loadedUrl = url;
        record.requestedUrl = null;
        record.failedUrl = null;
        record.retryAt = 0;
        record.displayError = false;
        renderCameras();
      };
      image.onerror = () => {
        if (record.requestedUrl !== url) return;
        record.requestedUrl = null;
        record.failedUrl = url;
        record.retryAt = Date.now() + 60000;
        record.displayError = true;
        renderCameras();
      };
      image.src = url;
    }
    return record;
  }
  function cameraList() {
    if (!state.cameras.length) return [];
    const index = Math.max(0, state.cameras.findIndex(camera => camera.id === state.activeId));
    return Array.from({ length: Math.min(3, state.cameras.length) }, (_, offset) => state.cameras[(index + offset) % state.cameras.length]);
  }
  function renderCamera(fields, camera) {
    if (!camera) {
      fields.card.hidden = true;
      return;
    }
    fields.card.hidden = false;
    const record = imageRecord(camera);
    const delayed = Boolean(camera.stale || camera.error || record.displayError || state.offline || (record.image && !camera.available));
    const unchanged = finite(camera.unchanged_seconds) && camera.unchanged_seconds > Math.max(1800, (finite(camera.refresh_seconds) ? camera.refresh_seconds : 300) * 6);
    const hasImage = Boolean(record.image);
    fields.card.dataset.cameraId = camera.id;
    fields.card.dataset.hasImage = String(hasImage);
    const existing = fields.stage.querySelector("img");
    if (existing !== record.image) {
      existing?.remove();
      if (record.image) fields.stage.append(record.image);
    }
    setText(fields.name, camera.name || "Regional view");
    setText(fields.region, String(camera.region || "Pacific Northwest").toUpperCase());
    setText(fields.status, hasImage ? delayed ? "Delayed" : unchanged ? "Image unchanged" : "Camera image" : record.requestedUrl ? "Connecting" : "Unavailable");
    fields.status.dataset.state = hasImage ? delayed ? "delayed" : unchanged ? "unchanged" : "ready" : "offline";
    const checked = age(camera.last_fetched_at);
    setText(fields.checked, checked ? `Checked ${checked}` : "Waiting for a camera");
    setText(fields.placeholder, record.requestedUrl ? "Connecting to the camera" : "Camera temporarily unavailable");
    setText(fields.placeholderDetail, "The view will return automatically");
    setText(fields.credit, camera.attribution || "Camera source");
    const source = camera.source_page;
    const safeSource = typeof source === "string" && /^https?:\/\//i.test(source);
    fields.credit.hidden = !safeSource;
    if (safeSource && fields.credit.getAttribute("href") !== source) fields.credit.setAttribute("href", source);
    fields.card.setAttribute("aria-label", `${camera.name || "Regional view"}; ${hasImage ? delayed ? "delayed camera image" : unchanged ? "camera image unchanged" : "camera image" : "camera unavailable"}`);
  }
  function renderCameras() {
    const playing = Boolean(live.config && live.playbackState === "playing");
    if (!state.cameras.length) {
      if (playing) renderLiveHero();
      cardFields.forEach((fields, index) => {
        if (index === 0 && playing) return;
        fields.card.hidden = false;
        if (state.offline) {
          setText(fields.status, "Reconnecting");
          fields.status.dataset.state = "offline";
          setText(fields.placeholder, "Reconnecting to the weather wall");
          setText(fields.placeholderDetail, "The view will return automatically");
        }
      });
      return;
    }
    const selected = cameraList();
    if (playing) {
      renderLiveHero();
      renderCamera(cardFields[1], selected[0]);
      renderCamera(cardFields[2], selected[1]);
    } else {
      setText(el("hero-view-label"), "REGIONAL VIEW");
      cardFields.forEach((fields, index) => renderCamera(fields, selected[index]));
    }
    const activeIndex = state.cameras.findIndex(camera => camera.id === state.activeId);
    const dots = el("rotation-dots");
    if (dots.children.length !== state.cameras.length) {
      dots.replaceChildren(...state.cameras.map(() => document.createElement("span")));
    }
    Array.from(dots.children).forEach((dot, index) => dot.classList.toggle("active", index === activeIndex));
    setText(el("rotation-position"), `${String(activeIndex + 1).padStart(2, "0")} / ${String(state.cameras.length).padStart(2, "0")}`);
    el("next-camera").disabled = state.cameras.length < 2;
    el("pause-rotation").disabled = state.cameras.length < 2;
  }
  function finite(value) { return typeof value === "number" && Number.isFinite(value); }
  function direction(value) {
    if (finite(value)) {
      const points = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"];
      return points[Math.round(((value % 360) + 360) % 360 / 22.5) % 16];
    }
    return typeof value === "string" && value ? value : "—";
  }
  function weatherIcon(description) {
    const condition = String(description || "").toLowerCase();
    const paths = /thunder|storm/.test(condition) ? '<path d="M14 37h34a10 10 0 0 0-2-20 15 15 0 0 0-28-1 11 11 0 0 0-4 21Z"/><path d="m34 34-10 15h10l-6 11"/>' : /rain|drizzle|shower/.test(condition) ? '<path d="M16 35h34a10 10 0 0 0-2-20 15 15 0 0 0-28-1 11 11 0 0 0-4 21Z"/><path d="m20 43-3 7m15-7-3 7m15-7-3 7"/>' : /snow|sleet/.test(condition) ? '<path d="M16 35h34a10 10 0 0 0-2-20 15 15 0 0 0-28-1 11 11 0 0 0-4 21Z"/><path d="M19 43v10m-4-8 8 6m0-6-8 6m28-8v10m-4-8 8 6m0-6-8 6"/>' : /clear|sunny|fair/.test(condition) ? '<circle cx="32" cy="32" r="12"/><path d="M32 5v8m0 38v8M5 32h8m38 0h8M13 13l6 6m26 26 6 6m0-38-6 6M19 45l-6 6"/>' : '<path d="M16 43h34a10 10 0 0 0-2-20 15 15 0 0 0-28-1 11 11 0 0 0-4 21Z"/>';
    const glyph = el("weather-glyph");
    if (glyph.dataset.icon !== paths) { glyph.innerHTML = `<svg viewBox="0 0 64 64">${paths}</svg>`; glyph.dataset.icon = paths; }
  }
  function renderWeather() {
    const weather = state.dashboard?.weather;
    if (!weather) return;
    const hasTemperature = finite(weather.temperature_f);
    const hasObservation = hasTemperature || finite(weather.relative_humidity_percent) || finite(weather.dewpoint_f) || Boolean(weather.description);
    setText(el("temperature"), hasTemperature ? Math.round(weather.temperature_f) : "--");
    setText(el("humidity"), finite(weather.relative_humidity_percent) ? Math.round(weather.relative_humidity_percent) : "--");
    setText(el("dew-point"), finite(weather.dewpoint_f) ? Math.round(weather.dewpoint_f) : "--");
    setText(el("weather-description"), weather.description || (weather.available ? "Local conditions" : "Conditions unavailable"));
    const observed = validDate(weather.observed_at);
    setText(el("weather-observed"), observed ? `Observed at ${observationFormat.format(observed)} · ${age(weather.observed_at)}` : hasObservation ? "Observation time unavailable" : "Waiting for local weather observations");
    setText(el("wind-speed"), finite(weather.wind_mph) ? Math.round(weather.wind_mph) : "--");
    setText(el("wind-direction"), finite(weather.wind_mph) && weather.wind_mph < 0.5 ? "Calm" : direction(weather.wind_direction));
    const checked = age(weather.last_fetched_at);
    const stale = Boolean(weather.stale || state.offline || (!weather.available && hasObservation));
    setText(el("weather-health"), stale ? `Delayed${checked ? ` · checked ${checked}` : ""}` : checked ? `Checked ${checked}` : "Waiting for observations");
    el("weather-health").style.color = stale ? "var(--amber)" : "";
    weatherIcon(weather.description);
    setText(el("weather-location"), "OUTDOOR OBSERVATIONS");
    setText(el("weather-source"), `${weather.station_label || "PDX airport"} · ${weather.source_label || "NWS"}`);
  }
  function renderAlerts() {
    const alerts = state.dashboard?.alerts;
    const summary = el("alert-summary");
    const items = Array.isArray(alerts?.items) ? alerts.items.filter(item => [item.ends, item.expires].every(value => !value || (validDate(value) && validDate(value).getTime() > Date.now()))) : [];
    if (items.length) {
      const priority = { Extreme: 0, Severe: 1, Moderate: 2, Minor: 3, Unknown: 4 };
      const first = [...items].sort((a, b) => (priority[a.severity] ?? 4) - (priority[b.severity] ?? 4))[0];
      summary.dataset.state = /Extreme|Severe/i.test(first.severity || "") ? "warning" : "alert";
      const headline = first.headline || first.event || "Regional weather alert";
      setText(el("alert-message"), `${headline}${items.length > 1 ? ` · +${items.length - 1} more` : ""}${alerts?.stale || state.offline ? " · alert check delayed" : ""}`);
    } else if (alerts?.available && !alerts.stale && !state.offline) {
      summary.dataset.state = "clear";
      setText(el("alert-message"), "No active weather alerts for the Portland area");
    } else {
      summary.dataset.state = "unknown";
      setText(el("alert-message"), alerts ? "Weather alerts unavailable · checking again automatically" : "Checking regional weather alerts");
    }
    summary.title = el("alert-message").textContent;
  }
  function render() {
    renderCameras();
    renderWeather();
    renderAlerts();
    const connection = el("connection-message");
    connection.dataset.state = state.offline ? "offline" : "ready";
    setText(connection, state.offline ? "RECONNECTING AUTOMATICALLY" : "REFRESHES AUTOMATICALLY");
  }
  function nextCamera() {
    if (state.cameras.length < 2) return;
    const index = state.cameras.findIndex(camera => camera.id === state.activeId);
    state.activeId = state.cameras[(index + 1) % state.cameras.length].id;
    state.rotationStarted = Date.now();
    el("rotation-progress").style.width = "0%";
    renderCameras();
  }
  async function poll() {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 9000);
    try {
      const response = await fetch("/api/dashboard", { cache: "no-store", signal: controller.signal });
      if (!response.ok) throw new Error(`Dashboard request failed (${response.status})`);
      const dashboard = await response.json();
      if (!dashboard || typeof dashboard !== "object" || !Array.isArray(dashboard.cameras)) throw new Error("Invalid dashboard response");
      state.dashboard = dashboard;
      const configured = dashboard.cameras.filter(camera => camera && typeof camera.id === "string");
      const ready = configured.filter(camera => camera.available || state.imageCache.get(camera.id)?.image);
      state.cameras = ready.length ? ready : configured;
      if (!state.cameras.some(camera => camera.id === state.activeId)) {
        state.activeId = state.cameras[0]?.id || null;
        state.rotationStarted = Date.now();
      }
      state.offline = false;
      syncLiveConfig(dashboard.live_camera);
      setTimezone(dashboard.location?.timezone || "America/Los_Angeles");
    } catch (_) { state.offline = true; }
    finally { clearTimeout(timeout); render(); setTimeout(poll, POLL_MS); }
  }
  el("pause-rotation").addEventListener("click", () => {
    state.paused = !state.paused;
    const button = el("pause-rotation");
    button.setAttribute("aria-pressed", String(state.paused));
    rotationLabels();
    state.rotationStarted = Date.now();
  });
  el("next-camera").addEventListener("click", nextCamera);
  setTimezone("America/Los_Angeles");
  requestWakeLock();
  updateClock();
  setInterval(() => {
    updateClock();
    checkLiveProgress();
    const elapsed = Date.now() - state.rotationStarted;
    if (!state.paused && state.cameras.length > 1 && elapsed >= ROTATE_MS) nextCamera();
    const progress = state.paused || state.cameras.length < 2 ? 0 : Math.min(100, (Date.now() - state.rotationStarted) / ROTATE_MS * 100);
    el("rotation-progress").style.width = `${progress}%`;
  }, 1000);
  setInterval(render, 30000);
  poll();
})();
