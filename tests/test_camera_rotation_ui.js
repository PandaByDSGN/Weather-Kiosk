"use strict";

const assert = require("node:assert/strict");
const test = require("node:test");

let createCameras, createSnapshots, createPlayback;
test.before(async () => {
  ({ createCameras, createSnapshots } = await import("../web/cameras.js"));
  ({ createPlayback } = await import("../web/playback.js"));
});

function camera(id) {
  return { id, name: `Camera ${id}`, region: "Portland", available: true,
    image_url: `/api/cameras/${id}/image?v=1`, source_page: "https://provider.test/cameras",
    attribution: "Camera courtesy of provider", last_fetched_at: "2026-12-04T20:00:00Z", refresh_seconds: 300 };
}

function harness(options = {}) {
  let now = 1000000;
  const requests = [], imageRequests = [], images = [], canvases = [], created = [];
  const nodes = new Map(), variables = new Map(), changes = [];
  function node(tag = "div") {
    return { tagName: tag.toUpperCase(), children: [], attributes: {}, dataset: {}, style: {}, hidden: false, textContent: "",
      classList: { names: new Set(), toggle(name, active) { if (active) this.names.add(name); else this.names.delete(name); } },
      setAttribute(name, value) { this.attributes[name] = value; },
      getAttribute(name) { return this.attributes[name]; },
      removeAttribute(name) { delete this[name]; delete this.attributes[name]; },
      append(...children) { children.forEach(child => { child.remove?.(); child.parent = this; this.children.push(child); }); },
      replaceChildren(...children) { this.children = []; this.append(...children); },
      querySelector(selector) { return this.children.find(child => child.tagName.toLowerCase() === selector) || null; },
      remove() { if (this.parent) this.parent.children = this.parent.children.filter(child => child !== this); this.parent = null; } };
  }
  class TestImage {
    constructor() { Object.assign(this, node("img")); this.complete = false; this.naturalWidth = 0; this.naturalHeight = 0; images.push(this); }
    set src(url) { this.url = url; imageRequests.push(url); }
    get src() { return this.url; }
    resolve() { this.complete = true; this.naturalWidth = 320; this.naturalHeight = 240; this.onload?.(); }
    reject() { this.complete = true; this.onerror?.(); }
  }
  const el = id => { if (!nodes.has(id)) nodes.set(id, node()); return nodes.get(id); };
  const configured = options.cameras || [camera("a"), camera("b"), camera("c")];
  const state = { dashboard: { cameras: configured }, configuredCameras: configured, cameras: [],
    activeId: options.activeId === undefined ? configured[0]?.id || null : options.activeId,
    paused: false, rotationStarted: 123, offline: false, imageCache: new Map() };
  const preload = options.preload === undefined ? configured.map(item => item.id) : options.preload;
  configured.forEach(item => {
    if (!preload.includes(item.id)) return;
    const image = new TestImage();
    image.complete = true; image.naturalWidth = 320; image.naturalHeight = 240; image.url = item.image_url;
    image.pixels = item.id;
    state.imageCache.set(item.id, { image, loadedUrl: item.image_url, requestedUrl: null,
      failedUrl: null, retryAt: 0, displayError: false });
  });
  const cardFields = [0, 1, 2].map(() => ({ card: node("article"), stage: node(), name: node(), region: node(),
    checked: node(), status: node(), credit: node("a"), placeholder: node(), placeholderDetail: node(),
    snapshotButton: node("button"), snapshotFeedback: node(), snapshotMessage: node(), snapshotLink: node("a"),
    snapshot: { busy: false, state: "ready", message: "", filename: null, url: null, cameraName: null } }));
  const video = { hidden: !options.live, videoWidth: 720, videoHeight: 404, readyState: 4, paused: false,
    playCalls: 0, pauseCalls: 0, play() { this.playCalls++; }, pause() { this.pauseCalls++; } };
  const live = { config: options.live ? { id: "downtown", name: "Downtown Portland", region: "Downtown Portland" } : null,
    playbackState: options.live ? "playing" : "disabled" };
  const document = { documentElement: { style: {
    getPropertyValue: name => variables.get(name) || "",
    setProperty: (name, value) => { variables.set(name, value); changes.push([name, value]); } } },
    createElement(tag) {
      created.push(tag);
      if (tag !== "canvas") return node(tag);
      const canvas = { width: 0, height: 0,
        getContext() { return { drawImage(image) { canvas.pixels = image.pixels; } }; },
        toBlob(callback) { const blob = new Blob([canvas.pixels || "live"], { type: "image/jpeg" });
          if (options.deferEncoding) canvas.finish = () => callback(blob); else callback(blob); } };
      canvases.push(canvas);
      return canvas;
    } };
  const snapshots = createSnapshots({ cardFields, live, video, document,
    location: { href: "http://kiosk.test/", origin: "http://kiosk.test" },
    setTimeout: () => 1, clearTimeout: () => {},
    fetch: async (url, request) => { requests.push({ url, ...request });
      return { status: 201, json: async () => ({ filename: "saved.jpg", url: "/api/snapshots/saved.jpg" }) }; } });
  const cameras = createCameras({ state, cardFields, live, el, snapshots, document, Image: TestImage,
    requestFrame: options.requestFrame, clock: () => now });
  const context = { ...cameras, ...snapshots };
  return { context, state, configured, cardFields, video, live, el, images, imageRequests, requests, canvases,
    variables, changes, created, advance: value => { now += value; },
    pending: id => images.findLast(image => image.src === configured.find(item => item.id === id).image_url && image.onload) };
}

test("confirmed unavailable feeds are excluded even with a retained good image", () => {
  const h = harness();
  h.configured[1].display_unavailable = true;
  h.context.renderCameras();
  assert.deepEqual(Array.from(h.state.cameras, item => item.id), ["a", "c"]);
  assert.equal(h.el("rotation-dots").children.length, 2);
  assert.ok(h.el("rotation-dots").children.every(dot => dot.tagName === "SPAN"));
  assert.deepEqual(h.el("rotation-dots").children.map(dot => dot.dataset.cameraId), ["a", "c"]);
  h.context.nextCamera();
  assert.equal(h.state.activeId, "c");
  h.context.nextCamera();
  assert.equal(h.state.activeId, "a");
});

test("ordinary transient failures keep the last good camera visible and eligible", () => {
  const h = harness();
  Object.assign(h.configured[0], { error: "Source temporarily unavailable", stale: true, display_unavailable: false });
  h.state.imageCache.get("a").displayError = true;
  h.context.renderCameras();
  assert.deepEqual(Array.from(h.state.cameras, item => item.id), ["a", "b", "c"]);
  assert.equal(h.cardFields[0].card.dataset.cameraId, "a");
  assert.equal(h.cardFields[0].status.textContent, "Delayed");
  assert.equal(h.cardFields[0].snapshotButton.disabled, false);
});

test("removal chooses the next usable ID and recovery does not jump a healthy active view", () => {
  const h = harness({ activeId: "b" });
  h.context.renderCameras();
  h.configured[1].display_unavailable = true;
  h.context.renderCameras();
  assert.equal(h.state.activeId, "c");
  const rotationStarted = h.state.rotationStarted;
  h.advance(2000);
  h.configured[1].display_unavailable = false;
  h.context.renderCameras();
  assert.equal(h.state.activeId, "c");
  assert.equal(h.state.rotationStarted, rotationStarted);
  assert.deepEqual(Array.from(h.state.cameras, item => item.id), ["a", "b", "c"]);
});

test("first boot shows the fallback while decoded images join automatically", () => {
  const h = harness({ preload: [] });
  h.context.renderCameras();
  assert.equal(h.state.cameras.length, 0);
  assert.ok(h.cardFields.every(fields => fields.card.dataset.unavailable === "true"));
  assert.equal(h.imageRequests.length, 3, "all configured sources can recover without selection");
  h.pending("b").resolve();
  assert.deepEqual(Array.from(h.state.cameras, item => item.id), ["b"]);
  assert.equal(h.state.activeId, "b");
  assert.equal(h.cardFields[0].card.dataset.cameraId, "b");
  assert.equal(h.cardFields[0].snapshotButton.disabled, false);
});

test("a browser image failure skips a source and retries it without rotating into it", () => {
  const h = harness({ preload: ["b", "c"], activeId: "b" });
  h.context.renderCameras();
  h.pending("a").reject();
  assert.deepEqual(Array.from(h.state.cameras, item => item.id), ["b", "c"]);
  const requests = h.imageRequests.length;
  h.advance(59999); h.context.renderCameras();
  assert.equal(h.imageRequests.length, requests);
  h.advance(1); h.context.renderCameras();
  assert.equal(h.imageRequests.length, requests + 1);
  h.pending("a").resolve();
  assert.deepEqual(Array.from(h.state.cameras, item => item.id), ["a", "b", "c"]);
  assert.equal(h.state.activeId, "b");
});

test("empty slots keep their dimensions and have no real image, ID, credit, or snapshot", () => {
  const h = harness();
  h.context.renderCameras();
  h.configured.forEach(item => { item.display_unavailable = true; });
  h.context.renderCameras();
  assert.equal(h.state.activeId, null);
  assert.equal(h.el("rotation-position").textContent, "-- / --");
  assert.equal(h.el("next-camera").disabled, true);
  for (const fields of h.cardFields) {
    assert.equal(fields.card.hidden, false);
    assert.equal(fields.card.dataset.unavailable, "true");
    assert.equal(fields.card.dataset.cameraId, undefined);
    assert.equal(fields.stage.querySelector("img"), null);
    assert.equal(fields.credit.hidden, true);
    assert.equal(fields.snapshotButton.disabled, true);
    assert.equal(fields.placeholder.textContent, "Camera temporarily unavailable");
    assert.equal(fields.placeholderDetail.textContent, "Weather illustration");
  }
});

test("one live hero remains untouched while all still feeds are unavailable", () => {
  const h = harness({ live: true });
  h.configured.forEach(item => { item.display_unavailable = true; });
  h.context.renderCameras();
  assert.equal(h.cardFields[0].card.dataset.unavailable, "false");
  assert.equal(h.cardFields[0].snapshotButton.disabled, false);
  assert.equal(h.context.snapshotFrame(h.cardFields[0]).cameraId, "downtown-live");
  assert.equal(h.cardFields[1].card.dataset.unavailable, "true");
  assert.equal(h.cardFields[2].card.dataset.unavailable, "true");
  assert.equal(h.video.playCalls, 0);
  assert.equal(h.video.pauseCalls, 0);
  assert.equal(h.live.playbackState, "playing");
  assert.ok(!h.created.includes("video"));
});

test("fallback art follows the loaded seasonal day/night asset without repeated writes", () => {
  const h = harness();
  const image = h.el("weather-background-art");
  Object.assign(image, { hidden: false, complete: true, naturalWidth: 1920 });
  image.setAttribute("src", "/weather-backgrounds/snow-winter-night.webp");
  h.context.syncUnavailableArtwork(); h.context.syncUnavailableArtwork();
  assert.equal(h.variables.get("--camera-fallback-art"), 'url("/weather-backgrounds/snow-winter-night.webp")');
  assert.equal(h.changes.length, 1);
  image.setAttribute("src", "/weather-backgrounds/clear-spring-day.webp");
  h.context.syncUnavailableArtwork();
  assert.equal(h.variables.get("--camera-fallback-art"), 'url("/weather-backgrounds/clear-spring-day.webp")');
  image.hidden = true; h.context.syncUnavailableArtwork();
  assert.equal(h.variables.get("--camera-fallback-art"), "none");
});

test("a pending snapshot keeps its frozen pixels and ID when that feed is removed", async () => {
  const h = harness({ deferEncoding: true });
  h.context.renderCameras();
  const fields = h.cardFields[0];
  const pending = h.context.saveSnapshot(fields);
  assert.equal(h.canvases[0].pixels, "a");
  h.configured.forEach(item => { item.display_unavailable = true; });
  h.context.renderCameras();
  assert.equal(fields.card.dataset.unavailable, "true");
  assert.equal(h.context.snapshotFrame(fields), null);
  h.canvases[0].finish(); await pending;
  assert.equal(h.requests[0].headers["X-Camera-Id"], "a");
  assert.equal(await h.requests[0].body.text(), "a");
  assert.equal(fields.snapshot.message, "Saved Camera a on Pi");
  assert.equal(fields.snapshotButton.disabled, true);
});

test("an empty configured pool and a paused rotation recover without an index reset", () => {
  const empty = harness({ cameras: [], preload: [] });
  empty.context.renderCameras();
  assert.ok(empty.cardFields.every(fields => fields.card.dataset.unavailable === "true"));
  const h = harness({ activeId: "b" });
  h.state.paused = true;
  h.context.renderCameras();
  h.configured[0].display_unavailable = true; h.context.renderCameras();
  h.configured[0].display_unavailable = false; h.context.renderCameras();
  assert.equal(h.state.activeId, "b");
  assert.equal(h.state.paused, true);
  assert.equal(h.state.rotationStarted, 123);
});

test("the selector follows usable cameras and keeps a manual choice for a full rotation", () => {
  const h = harness({ live: true });
  h.configured[1].display_unavailable = true;
  h.context.renderCameras();
  const menu = h.el("select-camera");
  assert.deepEqual(menu.children.map(option => option.value), ["a", "c"]);
  const firstOption = menu.children[0];
  h.context.selectCamera("b");
  assert.equal(menu.value, "a");
  h.context.selectCamera("c");
  assert.equal(menu.value, "c");
  assert.equal(h.cardFields[1].card.dataset.cameraId, "c");
  assert.equal(h.cardFields[0].card.dataset.cameraId, "downtown");
  assert.equal(menu.children[0], firstOption);
  h.advance(44999);
  h.context.tickRotation();
  assert.equal(menu.value, "c");
  h.advance(1);
  h.context.tickRotation();
  assert.equal(menu.value, "a");
  h.context.toggleRotation();
  h.context.selectCamera("c");
  h.advance(60000);
  h.context.tickRotation();
  assert.equal(menu.value, "c", "choosing a camera does not unpause rotation");
  assert.equal(h.video.pauseCalls, 0);
});

test("several image completions in a frame schedule only one camera update", () => {
  const frames = [];
  const h = harness({ preload: [], requestFrame: callback => frames.push(callback) });
  h.context.renderCameras();
  for (const camera of h.configured) h.pending(camera.id).resolve();
  assert.equal(frames.length, 1);
  frames.shift()();
  assert.equal(h.state.cameras.length, 3);
  assert.deepEqual(frames, []);
});

function playbackHarness() {
  const h = harness();
  const { el, live, video, cardFields } = h;
  const events = {}, timers = new Map(), players = [];
  let now = 1000000;
  const quality = { totalVideoFrames: 0, droppedVideoFrames: 0 };
  Object.assign(video, {
    dataset: {}, currentTime: 0,
    addEventListener(type, handler) { events[type] = handler; },
    getVideoPlaybackQuality: () => quality,
    load() { this.currentTime = 0; },
    removeAttribute() {},
  });
  class FakeHls {
    static Events = { ERROR: "error", MANIFEST_PARSED: "manifest" };
    static isSupported() { return true; }
    constructor() {
      assert.ok(players.every(player => player.destroyed), "release the previous decoder before reconnecting");
      this.handlers = {};
      players.push(this);
    }
    on(type, handler) { this.handlers[type] = handler; }
    attachMedia(node) { assert.equal(node, video); }
    loadSource() { this.handlers.manifest(); }
    destroy() { this.destroyed = true; }
  }
  const playback = createPlayback({
    el, live, video, cards: cardFields.map(field => field.card), Hls: FakeHls,
    renderCameras: h.context.renderCameras, rotationLabels: h.context.rotationLabels,
    clock: () => now, setTimeout: (callback, delay) => { timers.set(callback, delay); return callback; },
    clearTimeout: callback => timers.delete(callback),
  });
  const config = { id: "live", url: "https://camera.test/live.m3u8", name: "Downtown Portland" };
  playback.syncLiveConfig(config);
  h.context.renderCameras();
  function step(ms, frames, drops = 0, advance = true) {
    now += ms;
    if (advance) video.currentTime += ms / 1000;
    Object.assign(quality, { totalVideoFrames: frames, droppedVideoFrames: drops });
    playback.checkLiveProgress();
  }
  return { ...h, playback, config, players, timers, events, step };
}

test("a moving media clock cannot hide a stalled decoder or all-dropped frames", () => {
  const h = playbackHarness();
  h.step(1000, 30);
  assert.equal(h.video.dataset.playbackState, "live");
  h.playback.syncLiveConfig(h.config);
  assert.equal(h.players.length, 1);
  h.step(10000, 30);
  assert.equal(h.live.playbackState, "playing");
  h.step(6000, 55, 25);
  assert.equal(h.live.playbackState, "reconnecting");
  assert.equal(h.players[0].destroyed, true);
  assert.deepEqual([...h.timers.values()], [15000]);
  const retry = [...h.timers.keys()][0];
  h.timers.delete(retry);
  retry();
  h.step(1000, 1);
  assert.equal(h.players.length, 2);
  assert.equal(h.live.playbackState, "playing", "presentation count restarts at zero after reconnect");
  h.players[0].handlers.error(null, { fatal: true });
  assert.equal(h.live.playbackState, "playing", "ignore stale player callbacks");
});

test("browsers without frame counters use the media clock, but still detect a stalled clock", () => {
  for (const unsupported of [undefined, () => { throw new Error("unsupported"); }]) {
    const h = playbackHarness();
    h.video.getVideoPlaybackQuality = unsupported;
    h.step(1000, 0);
    assert.equal(h.live.playbackState, "playing");
    h.step(16000, 0, 0, false);
    assert.equal(h.live.playbackState, "reconnecting");
  }
});

test("without a presented frame the initial connection times out", () => {
  const h = playbackHarness();
  h.step(1000, 0);
  assert.equal(h.live.playbackState, "starting");
  h.step(29000, 20, 20);
  assert.equal(h.live.playbackState, "reconnecting");
  assert.equal(h.video.dataset.failureReason, "Live view did not start");
});

test("fallback photos retain visible warnings alongside the live reconnect message", () => {
  const h = playbackHarness();
  h.step(1000, 30);
  const hero = h.cardFields[0];
  assert.equal(hero.status.hidden, true);
  h.configured[0].unchanged_seconds = 8000;
  h.events.error();
  assert.equal(h.el("live-status").textContent, "Reconnecting live view");
  assert.equal(hero.status.textContent, "Image unchanged");
  assert.equal(hero.status.hidden, false);
  h.configured[0].stale = true;
  h.context.renderCameras();
  assert.equal(hero.status.textContent, "Delayed");
  assert.equal(hero.status.hidden, false);
  h.playback.syncLiveConfig(null);
  assert.equal(h.timers.size, 0);
  assert.equal(h.el("live-status").hidden, true);
});
