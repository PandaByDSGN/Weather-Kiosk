"use strict";

const assert = require("node:assert/strict");
const test = require("node:test");

let createSnapshots;
test.before(async () => {
  ({ createSnapshots } = await import("../web/cameras.js"));
});

function node() {
  return { textContent: "", dataset: {}, hidden: false, attributes: {},
    setAttribute(key, value) { this.attributes[key] = value; },
    removeAttribute(key) { delete this[key]; delete this.attributes[key]; } };
}

function harness(options = {}) {
  const events = [], requests = [], canvases = [], timers = new Map();
  let timerId = 0;
  const fields = [0, 1, 2].map(index => ({ card: { hidden: false, dataset: { cameraId: `camera-${index}` } },
    name: { textContent: `Camera ${index}` },
    image: { naturalWidth: 640, naturalHeight: 480, complete: true, hidden: false, pixels: `pixels-${index}` },
    snapshotButton: node(), snapshotFeedback: node(), snapshotMessage: node(), snapshotLink: node(),
    snapshot: { busy: false, state: "ready", message: "", filename: null, url: null, cameraName: null },
    stage: null }));
  fields.forEach(item => { item.stage = { querySelector: () => item.image }; });
  const video = { videoWidth: 720, videoHeight: 404, readyState: 4, hidden: false, pixels: "live-at-click" };
  const live = { playbackState: "disabled" };
  const document = { createElement(kind) {
    assert.equal(kind, "canvas");
    const canvas = { width: 0, height: 0,
      getContext() { return { drawImage(image, x, y, width, height) {
        if (options.drawError) throw options.drawError;
        events.push({ type: "draw", image, pixels: image.pixels, x, y, width, height });
      } }; },
      toBlob(callback, type, quality) {
        events.push({ type: "encode", mime: type, quality });
        const result = options.blob === undefined ? new Blob(["test image"], { type: "image/jpeg" }) : options.blob;
        if (options.deferEncoding) canvas.finishEncoding = () => callback(result);
        else callback(result);
      } };
    canvases.push(canvas);
    return canvas;
  } };
  const ctx = createSnapshots({ cardFields: fields, live, video, document,
    location: { href: "http://kiosk.test:8765/", origin: "http://kiosk.test:8765" },
    setTimeout: (callback, delay) => { timers.set(++timerId, { callback, delay }); return timerId; },
    clearTimeout: id => timers.delete(id),
    fetch: async (url, request) => {
      events.push({ type: "upload" }); requests.push({ url, ...request });
      if (options.fetch) return options.fetch(url, request);
      return { status: 201, json: async () => ({ filename: "20261121-camera.jpg", url: "/api/snapshots/20261121-camera.jpg" }) };
    } });
  return { ctx, fields, video, live, canvases, events, requests, timers };
}

test("snapshot availability follows the actual decoded visible frame", () => {
  const h = harness(), fields = h.fields[1];
  h.ctx.renderSnapshotControl(fields);
  assert.equal(fields.snapshotButton.disabled, false);
  assert.match(fields.snapshotButton.attributes["aria-label"], /Camera 1/);
  for (const change of [{ image: null }, { image: { naturalWidth: 0, naturalHeight: 0, complete: false } }]) {
    Object.assign(fields, change);
    h.ctx.renderSnapshotControl(fields);
    assert.equal(fields.snapshotButton.disabled, true);
  }
  fields.card.hidden = true;
  assert.equal(h.ctx.snapshotFrame(fields), null);
});

test("click freezes the still's pixels and ID before encoding, upload, or rotation", async () => {
  const h = harness({ deferEncoding: true }), fields = h.fields[1];
  const pending = h.ctx.saveSnapshot(fields);
  assert.equal(h.events[0].type, "draw");
  assert.equal(h.events[0].pixels, "pixels-1");
  assert.deepEqual([h.events[0].width, h.events[0].height], [640, 480]);
  assert.equal(h.requests.length, 0);
  assert.equal(fields.snapshotButton.disabled, true);
  fields.card.dataset.cameraId = "a-new-camera";
  fields.name.textContent = "A new rotating view";
  fields.image = { naturalWidth: 320, naturalHeight: 240, complete: true, pixels: "later image" };
  h.canvases[0].finishEncoding();
  await pending;
  assert.equal(h.requests[0].headers["X-Camera-Id"], "camera-1");
  assert.equal(h.requests[0].headers["X-Kiosk-Snapshot"], "1");
  assert.equal(h.requests[0].headers["Content-Type"], "image/jpeg");
  assert.equal(h.requests[0].url, "/api/snapshots");
  assert.equal(h.requests[0].method, "POST");
  assert.equal(h.requests[0].mode, "same-origin");
  assert.match(fields.snapshotMessage.textContent, /Saved Camera 1 on Pi/);
  assert.equal(fields.snapshotLink.href, "http://kiosk.test:8765/api/snapshots/20261121-camera.jpg");
  assert.equal(fields.snapshotLink.hidden, false);
  assert.equal(fields.snapshotLink.attributes.download, "20261121-camera.jpg");
  assert.match(fields.snapshotLink.attributes["aria-label"], /^Download saved picture/);
  assert.equal(fields.snapshotFeedback.hidden, false);
  assert.equal(fields.snapshotFeedback.dataset.state, "saved");
  assert.deepEqual([h.canvases[0].width, h.canvases[0].height], [0, 0], "release the temporary pixel buffer");
});

test("the live hero captures native video pixels using the dedicated live ID", async () => {
  const h = harness();
  h.live.playbackState = "playing";
  await h.ctx.saveSnapshot(h.fields[0]);
  assert.equal(h.events[0].image, h.video);
  assert.deepEqual([h.events[0].width, h.events[0].height], [720, 404]);
  assert.equal(h.requests[0].headers["X-Camera-Id"], "downtown-live");
  assert.equal(h.live.playbackState, "playing");
});

test("a reconnecting hero captures its displayed fallback photo", async () => {
  const h = harness();
  h.live.playbackState = "reconnecting";
  await h.ctx.saveSnapshot(h.fields[0]);
  assert.equal(h.events[0].image, h.fields[0].image);
  assert.equal(h.requests[0].headers["X-Camera-Id"], "camera-0");
});

test("an oversized native frame is reduced with its aspect ratio preserved", async () => {
  const h = harness();
  Object.assign(h.fields[1].image, { naturalWidth: 4608, naturalHeight: 2592 });
  await h.ctx.saveSnapshot(h.fields[1]);
  assert.deepEqual([h.events[0].width, h.events[0].height], [2304, 1296]);
  assert.equal(h.events[1].mime, "image/jpeg");
  assert.equal(h.events[1].quality, 0.92);
});

test("repeated clicks cannot queue a second save for a busy card", async () => {
  let finish;
  const h = harness({ fetch: () => new Promise(resolve => { finish = resolve; }) });
  const first = h.ctx.saveSnapshot(h.fields[1]);
  await Promise.resolve(); await Promise.resolve();
  await h.ctx.saveSnapshot(h.fields[1]);
  assert.equal(h.requests.length, 1);
  assert.equal(h.canvases.length, 1);
  finish({ status: 201, json: async () => ({ filename: "saved.jpg", url: "/api/snapshots/saved.jpg" }) });
  await first;
  assert.equal(h.fields[1].snapshot.busy, false);
  assert.equal(h.fields[1].snapshotButton.disabled, false);
});

test("missing pixels and failed encoding report an error without an upload", async () => {
  for (const options of [{ missing: true }, { blob: null }]) {
    const h = harness(options);
    if (options.missing) h.fields[1].image = null;
    await h.ctx.saveSnapshot(h.fields[1]);
    assert.equal(h.requests.length, 0);
    assert.equal(h.fields[1].snapshotFeedback.dataset.state, "error");
    assert.equal(h.fields[1].snapshotLink.hidden, true);
    assert.equal(h.fields[1].snapshot.busy, false);
  }
});

test("encoded JPEGs over the backend limit are rejected before upload", async () => {
  const h = harness({ blob: { type: "image/jpeg", size: 4 * 1024 * 1024 + 1 } });
  await h.ctx.saveSnapshot(h.fields[1]);
  assert.equal(h.requests.length, 0);
  assert.match(h.fields[1].snapshotMessage.textContent, /too large/);
});

test("a browser capture restriction leaves playback unchanged and reports the failure", async () => {
  const error = new Error("Tainted canvas"); error.name = "SecurityError";
  const h = harness({ drawError: error });
  h.live.playbackState = "playing";
  await h.ctx.saveSnapshot(h.fields[0]);
  assert.equal(h.requests.length, 0);
  assert.equal(h.live.playbackState, "playing");
  assert.equal(h.fields[0].snapshotMessage.textContent, "This view cannot be saved by the browser");
});

test("a failed server save restores the button and never claims success", async () => {
  const h = harness({ fetch: async () => ({ status: 500, json: async () => ({ error: "Disk write failed" }) }) });
  await h.ctx.saveSnapshot(h.fields[1]);
  assert.equal(h.fields[1].snapshotFeedback.dataset.state, "error");
  assert.equal(h.fields[1].snapshotButton.disabled, false);
  assert.equal(h.fields[1].snapshotLink.hidden, true);
  assert.equal(h.fields[1].snapshot.filename, null);
  assert.equal(h.timers.size, 0);
});

test("uploads time out after twenty seconds and permit a later retry", async () => {
  const h = harness({ fetch: (url, request) => new Promise((resolve, reject) => {
    request.signal.addEventListener("abort", () => { const error = new Error("Aborted"); error.name = "AbortError"; reject(error); });
  }) });
  const pending = h.ctx.saveSnapshot(h.fields[1]);
  await Promise.resolve(); await Promise.resolve();
  const timer = [...h.timers.values()][0];
  assert.equal(timer.delay, 20000);
  timer.callback();
  await pending;
  assert.equal(h.fields[1].snapshotMessage.textContent, "Save timed out · try again");
  assert.equal(h.fields[1].snapshotButton.disabled, false);
});

test("storage limits and concurrent saves surface actionable bounded backend messages", async () => {
  for (const [status, message] of [[507, "Snapshot archive has no free space; existing snapshots have been preserved"],
    [429, "Another snapshot is being saved; please try again"], [503, "x".repeat(500)]]) {
    const h = harness({ fetch: async () => ({ status, json: async () => ({ error: message }) }) });
    await h.ctx.saveSnapshot(h.fields[1]);
    assert.equal(h.fields[1].snapshotMessage.textContent, message.slice(0, 240));
    assert.equal(h.fields[1].snapshotFeedback.dataset.state, "error");
    assert.equal(h.fields[1].snapshotLink.hidden, true);
  }
});

test("the saved picture link must stay on the kiosk's own origin", async () => {
  const h = harness({ fetch: async () => ({ status: 201,
    json: async () => ({ filename: "saved.jpg", url: "https://elsewhere.test/saved.jpg" }) }) });
  await h.ctx.saveSnapshot(h.fields[1]);
  assert.equal(h.fields[1].snapshotFeedback.dataset.state, "error");
  assert.equal(h.fields[1].snapshotLink.hidden, true);
});
