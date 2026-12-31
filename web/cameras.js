import { age, finite, sameOriginUrl, setText } from "./ui.js";

const ROTATE_MS = 45000;

export function imageUnchanged(camera) {
  const interval = finite(camera.refresh_seconds) ? camera.refresh_seconds : 300;
  return finite(camera.unchanged_seconds) && camera.unchanged_seconds > Math.max(1800, interval * 6);
}

export function cameraFields(card) {
  const field = selector => card.querySelector(selector);
  return {
    card, stage: field(".camera-stage"), name: field(".camera-name"), region: field(".camera-region"),
    checked: field(".camera-checked"), status: field(".camera-status"), credit: field(".camera-credit"),
    placeholder: field(".camera-placeholder span"), placeholderDetail: field(".camera-placeholder small"),
    snapshotButton: field(".camera-snapshot"), snapshotFeedback: field(".snapshot-feedback"),
    snapshotMessage: field(".snapshot-message"), snapshotLink: field(".snapshot-download"),
    snapshot: { busy: false, state: "ready", message: "", filename: null, url: null, cameraName: null },
  };
}

export function createSnapshots({
  cardFields, live, video, document = globalThis.document, location = globalThis.location,
  fetch = globalThis.fetch, setTimeout = globalThis.setTimeout, clearTimeout = globalThis.clearTimeout,
}) {
  function snapshotFrame(fields) {
    if (fields.card.hidden || fields.card.dataset.unavailable === "true") return null;
    const isLive = fields === cardFields[0] && live.playbackState === "playing" && !video.hidden;
    const source = isLive ? video : fields.stage.querySelector("img");
    const width = isLive ? source.videoWidth : source?.naturalWidth;
    const height = isLive ? source.videoHeight : source?.naturalHeight;
    const cameraId = isLive ? "downtown-live" : fields.card.dataset.cameraId;
    if (!cameraId || !source || source.hidden || !width || !height
        || (isLive ? source.readyState < 2 : !source.complete)) return null;
    return { source, width, height, cameraId, cameraName: fields.name.textContent || "this view" };
  }
  function renderSnapshotControl(fields) {
    const saving = fields.snapshot.busy;
    const frame = snapshotFrame(fields);
    const subject = saving ? fields.snapshot.cameraName : frame?.cameraName || fields.name.textContent || "this view";
    fields.snapshotButton.disabled = saving || !frame;
    fields.snapshotButton.setAttribute("aria-busy", String(saving));
    fields.snapshotButton.setAttribute("aria-label", saving ? `Saving a picture of ${subject} to Pi storage` : `Save a picture of ${subject} to Pi storage`);
    fields.snapshotButton.title = saving ? `Saving ${subject}…` : `Save a picture of ${subject} to Pi storage`;
    fields.snapshotFeedback.hidden = !fields.snapshot.message;
    fields.snapshotFeedback.dataset.state = fields.snapshot.state;
    setText(fields.snapshotMessage, fields.snapshot.message);
    fields.snapshotFeedback.title = fields.snapshot.filename ? `Saved on Pi: ${fields.snapshot.filename}` : fields.snapshot.message;
    fields.snapshotLink.hidden = !fields.snapshot.url;
    if (fields.snapshot.url) {
      fields.snapshotLink.href = fields.snapshot.url;
      fields.snapshotLink.setAttribute("download", fields.snapshot.filename || "");
      fields.snapshotLink.setAttribute("aria-label", `Download saved picture of ${fields.snapshot.cameraName}`);
    } else fields.snapshotLink.removeAttribute("href");
  }
  async function saveSnapshot(fields) {
    if (fields.snapshot.busy) return;
    let canvas;
    let timeout;
    try {
      const frame = snapshotFrame(fields);
      if (!frame) throw new Error("The picture is not ready to save");
      canvas = document.createElement("canvas");
      const scale = Math.min(1, 2304 / frame.width, 1296 / frame.height);
      canvas.width = Math.max(1, Math.round(frame.width * scale));
      canvas.height = Math.max(1, Math.round(frame.height * scale));
      const context = canvas.getContext("2d", { alpha: false });
      if (!context) throw new Error("The picture could not be captured");
      // Freeze the displayed pixels and camera identity in this click's task.
      // Encoding, uploads, and later rotations cannot change this canvas.
      context.drawImage(frame.source, 0, 0, canvas.width, canvas.height);
      fields.snapshot = { busy: true, state: "saving", message: `Saving ${frame.cameraName}…`, filename: null, url: null, cameraName: frame.cameraName };
      renderSnapshotControl(fields);
      const blob = await new Promise(resolve => canvas.toBlob(resolve, "image/jpeg", 0.92));
      canvas.width = 0;
      canvas.height = 0;
      if (!blob || blob.type !== "image/jpeg") throw new Error("The picture could not be encoded");
      if (blob.size > 4 * 1024 * 1024) throw new Error("The picture is too large to save");
      const controller = new AbortController();
      timeout = setTimeout(() => controller.abort(), 20000);
      const response = await fetch("/api/snapshots", { method: "POST", mode: "same-origin", cache: "no-store",
        headers: { "Content-Type": "image/jpeg", "X-Kiosk-Snapshot": "1", "X-Camera-Id": frame.cameraId },
        body: blob, signal: controller.signal });
      const result = await response.json();
      if (response.status !== 201) {
        const message = typeof result?.error === "string" ? result.error.trim().slice(0, 240) : "";
        throw new Error(message || "The Pi could not save the picture · try again");
      }
      if (!result || typeof result.filename !== "string" || !result.filename
          || typeof result.url !== "string") throw new Error("The Pi could not save the picture · try again");
      const savedUrl = sameOriginUrl(result.url, location, "The Pi returned an invalid saved picture link");
      fields.snapshot.state = "saved";
      fields.snapshot.filename = result.filename;
      fields.snapshot.url = savedUrl;
      fields.snapshot.message = `Saved ${frame.cameraName} on Pi`;
    } catch (error) {
      fields.snapshot.state = "error";
      fields.snapshot.filename = null;
      fields.snapshot.url = null;
      fields.snapshot.message = error.name === "AbortError" ? "Save timed out · try again"
        : error.name === "SecurityError" ? "This view cannot be saved by the browser"
        : error.message || "Could not save the picture · try again";
    } finally {
      clearTimeout(timeout);
      if (canvas) { canvas.width = 0; canvas.height = 0; }
      fields.snapshot.busy = false;
      renderSnapshotControl(fields);
    }
  }

  return { snapshotFrame, renderSnapshotControl, saveSnapshot };
}

export function createCameras({
  state, cardFields, live, el, snapshots, clock = Date.now, document = globalThis.document,
  Image = globalThis.Image, requestFrame = globalThis.requestAnimationFrame,
}) {
  let pendingRender = false;
  function scheduleCameraRender() {
    if (pendingRender) return;
    if (!requestFrame) return renderCameras();
    pendingRender = true;
    requestFrame(() => {
      pendingRender = false;
      renderCameras();
    });
  }

  function rotationLabels() {
    const subject = live.config ? "still-camera rotation" : "camera rotation";
    const label = `${state.paused ? "Resume" : "Pause"} ${subject}`;
    el("pause-rotation").setAttribute("aria-label", label);
    el("pause-rotation").title = label;
    el("next-camera").setAttribute("aria-label", live.config ? "Show next regional cameras" : "Show next camera");
    el("next-camera").title = live.config ? "Show next regional cameras" : "Show next camera";
  }
  function renderLiveHero() {
    const fields = cardFields[0];
    const camera = live.config;
    fields.card.hidden = false;
    fields.card.dataset.hasImage = "true";
    fields.card.dataset.unavailable = "false";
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
  function imageRecord(camera) {
    let record = state.imageCache.get(camera.id);
    if (!record) {
      record = { image: null, loadedUrl: null, requestedUrl: null, failedUrl: null, retryAt: 0, displayError: false };
      state.imageCache.set(camera.id, record);
    }
    const url = camera.image_url;
    // Images belong to their camera and move between cards. A new fetch only
    // happens when the backend supplies a new versioned image URL.
    if (url && url !== record.loadedUrl && url !== record.requestedUrl && (url !== record.failedUrl || clock() >= record.retryAt)) {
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
        scheduleCameraRender();
      };
      image.onerror = () => {
        if (record.requestedUrl !== url) return;
        record.requestedUrl = null;
        record.failedUrl = url;
        record.retryAt = clock() + 60000;
        record.displayError = true;
        scheduleCameraRender();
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
  function cameraUsable(camera) {
    if (!camera || camera.display_unavailable === true) return false;
    const image = state.imageCache.get(camera.id)?.image;
    return Boolean(image && image.complete && image.naturalWidth > 0 && image.naturalHeight > 0);
  }
  function syncCameraPool() {
    const configured = state.configuredCameras || state.cameras;
    const configuredIds = new Set(configured.map(camera => camera.id));
    for (const id of state.imageCache.keys()) {
      if (!configuredIds.has(id)) state.imageCache.delete(id);
    }
    // Probe every configured source after metadata updates so a skipped source
    // can decode and rejoin without being selected or disturbing the live video.
    configured.forEach(camera => { if (camera.display_unavailable !== true) imageRecord(camera); });
    const ready = configured.filter(cameraUsable);
    const previous = state.activeId;
    state.cameras = ready;
    if (!ready.some(camera => camera.id === previous)) {
      const start = Math.max(0, configured.findIndex(camera => camera.id === previous) + 1);
      const ids = new Set(ready.map(camera => camera.id));
      let selected = null;
      for (let offset = 0; offset < configured.length; offset++) {
        const candidate = configured[(start + offset) % configured.length];
        if (ids.has(candidate.id)) { selected = candidate.id; break; }
      }
      state.activeId = selected;
      if (selected !== previous) state.rotationStarted = clock();
    }
  }
  function renderCameraUnavailable(fields, camera) {
    fields.card.hidden = false;
    fields.card.dataset.hasImage = "false";
    fields.card.dataset.unavailable = "true";
    delete fields.card.dataset.cameraId;
    fields.stage.querySelector("img")?.remove();
    setText(fields.name, camera?.name || "Regional camera feeds");
    setText(fields.region, String(camera?.region || "Portland & the Northwest").toUpperCase());
    setText(fields.status, "Unavailable");
    fields.status.dataset.state = "offline";
    setText(fields.checked, state.offline ? "Reconnecting to the camera feeds" : "Checking for a new camera image");
    setText(fields.placeholder, "Camera temporarily unavailable");
    setText(fields.placeholderDetail, "Weather illustration");
    fields.credit.hidden = true;
    fields.credit.removeAttribute("href");
    fields.card.setAttribute("aria-label", `${camera?.name || "Regional cameras"}; temporarily unavailable; illustrated fallback`);
  }
  function syncUnavailableArtwork() {
    const image = el("weather-background-art");
    const source = !image.hidden && image.complete && image.naturalWidth > 0 ? image.getAttribute("src") : null;
    const value = source ? `url(${JSON.stringify(source)})` : "none";
    const style = document.documentElement.style;
    if (style.getPropertyValue("--camera-fallback-art") !== value) style.setProperty("--camera-fallback-art", value);
  }
  function renderCamera(fields, camera) {
    // syncCameraPool has already excluded every source without a decoded photo.
    fields.card.hidden = false;
    fields.card.dataset.unavailable = "false";
    const record = state.imageCache.get(camera.id);
    const delayed = camera.stale || camera.error || record.displayError || state.offline || !camera.available;
    const unchanged = imageUnchanged(camera);
    fields.card.dataset.cameraId = camera.id;
    fields.card.dataset.hasImage = "true";
    const existing = fields.stage.querySelector("img");
    if (existing !== record.image) {
      existing?.remove();
      fields.stage.append(record.image);
    }
    setText(fields.name, camera.name || "Regional view");
    setText(fields.region, String(camera.region || "Pacific Northwest").toUpperCase());
    setText(fields.status, delayed ? "Delayed" : unchanged ? "Image unchanged" : "Camera image");
    fields.status.dataset.state = delayed ? "delayed" : unchanged ? "unchanged" : "ready";
    const checked = age(camera.last_fetched_at, clock());
    setText(fields.checked, checked ? `Checked ${checked}` : "Waiting for a camera");
    setText(fields.credit, camera.attribution || "Camera source");
    const source = camera.source_page;
    const safeSource = typeof source === "string" && /^https?:\/\//i.test(source);
    fields.credit.hidden = !safeSource;
    if (safeSource && fields.credit.getAttribute("href") !== source) fields.credit.setAttribute("href", source);
    const status = delayed ? "delayed camera image" : unchanged ? "camera image unchanged" : "camera image";
    fields.card.setAttribute("aria-label", `${camera.name || "Regional view"}; ${status}`);
  }

  function renderSelector() {
    const menu = el("select-camera");
    const choices = state.cameras;
    if (menu.children.length !== choices.length || choices.some((camera, index) =>
      menu.children[index].value !== camera.id || menu.children[index].textContent !== camera.name)) {
      menu.replaceChildren(...choices.map(camera => {
        const option = document.createElement("option");
        option.value = camera.id;
        option.textContent = camera.name;
        return option;
      }));
    }
    menu.disabled = choices.length < 2;
    if (menu.value !== state.activeId) menu.value = state.activeId || "";
    menu.title = choices.length ? "Choose a regional camera" : "Waiting for regional cameras";
  }

  function renderCameras() {
    syncCameraPool();
    const playing = Boolean(live.config && live.playbackState === "playing");
    const selected = cameraList();
    const missing = (state.configuredCameras || []).filter(camera => !cameraUsable(camera));
    let fallback = 0;
    const renderSlot = (fields, camera) => {
      if (camera) renderCamera(fields, camera);
      else renderCameraUnavailable(fields, missing[fallback++] || null);
    };
    if (playing) {
      renderLiveHero();
      renderSlot(cardFields[1], selected[0]);
      renderSlot(cardFields[2], selected[1]);
    } else {
      setText(el("hero-view-label"), "REGIONAL VIEW");
      cardFields.forEach((fields, index) => renderSlot(fields, selected[index]));
    }
    // During live reconnects the large panel is a still; retain its own freshness warning.
    const status = cardFields[0].status;
    status.hidden = playing || Boolean(live.config && status.dataset.state === "ready");
    renderSelector();
    const activeIndex = state.cameras.findIndex(camera => camera.id === state.activeId);
    const dots = el("rotation-dots");
    if (dots.children.length !== state.cameras.length) {
      dots.replaceChildren(...state.cameras.map(() => document.createElement("span")));
    }
    Array.from(dots.children).forEach((dot, index) => {
      dot.classList.toggle("active", index === activeIndex);
      dot.dataset.cameraId = state.cameras[index].id;
      dot.title = state.cameras[index].name || "Regional camera";
    });
    setText(el("rotation-position"), state.cameras.length
      ? `${String(activeIndex + 1).padStart(2, "0")} / ${String(state.cameras.length).padStart(2, "0")}` : "-- / --");
    el("next-camera").disabled = state.cameras.length < 2;
    el("pause-rotation").disabled = state.cameras.length < 2;
    cardFields.forEach(snapshots.renderSnapshotControl);
  }

  function selectCamera(id) {
    if (!state.cameras.some(camera => camera.id === id)) return;
    state.activeId = id;
    state.rotationStarted = clock();
    el("rotation-progress").style.width = "0%";
    renderCameras();
  }

  function nextCamera() {
    if (state.cameras.length < 2) return;
    const index = state.cameras.findIndex(camera => camera.id === state.activeId);
    selectCamera(state.cameras[(index + 1) % state.cameras.length].id);
  }

  function toggleRotation() {
    state.paused = !state.paused;
    const button = el("pause-rotation");
    button.setAttribute("aria-pressed", String(state.paused));
    rotationLabels();
    state.rotationStarted = clock();
  }

  function tickRotation() {
    const rotating = !state.paused && state.cameras.length > 1;
    if (rotating && clock() - state.rotationStarted >= ROTATE_MS) nextCamera();
    const progress = rotating ? Math.min(100, (clock() - state.rotationStarted) / ROTATE_MS * 100) : 0;
    el("rotation-progress").style.width = `${progress}%`;
  }

  return { renderCameras, rotationLabels, selectCamera, nextCamera, toggleRotation, tickRotation, syncUnavailableArtwork };
}
