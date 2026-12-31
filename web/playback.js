import { setText } from "./ui.js";

// The media clock can advance even while Chromium is dropping every frame.
export function presentedFrames(video) {
  try {
    const quality = video.getVideoPlaybackQuality?.();
    if (!Number.isFinite(quality?.totalVideoFrames) || !Number.isFinite(quality?.droppedVideoFrames)) return null;
    return Math.max(0, quality.totalVideoFrames - quality.droppedVideoFrames);
  } catch {
    return null;
  }
}

export function createPlayback({
  el, video, cards, live, renderCameras, rotationLabels, clock = Date.now, Hls = globalThis.Hls,
  setTimeout = globalThis.setTimeout, clearTimeout = globalThis.clearTimeout,
}) {
  Object.assign(live, {
    config: null, hls: null, run: 0, playbackState: "disabled", retryAttempt: 0, retryTimer: null,
    startedAt: 0, lastProgressAt: 0, lastCurrentTime: 0, lastPresented: 0, stableSince: 0,
  });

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
    video.dataset.nextRetryAt = String(clock() + delay);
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
    live.startedAt = clock();
    live.lastProgressAt = 0;
    live.lastCurrentTime = 0;
    live.lastPresented = 0;
    video.dataset.lastProgressAt = "0";
    video.dataset.nextRetryAt = "0";
    delete video.dataset.failureReason;
    video.muted = true;
    video.defaultMuted = true;
    video.playsInline = true;
    livePlaybackState("starting");
    try {
      if (Hls?.isSupported()) {
        const player = new Hls({
          enableWorker: false, maxBufferLength: 10, backBufferLength: 0, maxMaxBufferLength: 20,
          maxBufferSize: 8 * 1024 * 1024, manifestLoadingMaxRetry: 1, levelLoadingMaxRetry: 1,
          fragLoadingMaxRetry: 1,
        });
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
    rotationLabels();
    if (config) startLiveAttempt();
    else { livePlaybackState("disabled"); video.dataset.lastProgressAt = "0"; video.dataset.nextRetryAt = "0"; }
  }
  function checkLiveProgress() {
    if (!["starting", "playing"].includes(live.playbackState)) return;
    const now = clock();
    const current = video.currentTime;
    if (Number.isFinite(current) && current < live.lastCurrentTime) live.lastCurrentTime = current;
    const presented = presentedFrames(video);
    // Reset the baseline after a media discontinuity; do not count the reset as progress.
    if (presented !== null && presented < live.lastPresented) live.lastPresented = presented;
    const framesAdvanced = presented === null || presented > live.lastPresented;
    if (video.readyState >= 2 && !video.paused && Number.isFinite(current)
        && current > live.lastCurrentTime + 0.01 && framesAdvanced) {
      live.lastPresented = presented ?? 0;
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

  // One persistent video node, one watchdog sample per second, one player at a time.
  video.addEventListener("canplay", () => playLive(live.run));
  video.addEventListener("error", () => failLive("Live stream unavailable"));
  video.addEventListener("ended", () => failLive("Live stream ended"));
  return { syncLiveConfig, checkLiveProgress };
}
