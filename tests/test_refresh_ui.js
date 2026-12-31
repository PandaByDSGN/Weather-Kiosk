"use strict";

const assert = require("node:assert/strict");
const test = require("node:test");

let createRefresh, sourcesNeedRefresh;
test.before(async () => {
  ({ createRefresh, sourcesNeedRefresh } = await import("../web/refresh.js"));
});

function freshDashboard() {
  return { cameras: [{ id: "camera", available: true, stale: false, error: null }],
    weather: { available: true, stale: false, temperature_f: 60, relative_humidity_percent: 47, dewpoint_f: 40 },
    alerts: { available: true, stale: false },
    refresh: { in_progress: false, requested_at: null, completed_at: null } };
}

function harness(fetch) {
  const elements = new Map();
  const timers = new Map();
  const state = { dashboard: freshDashboard(), imageCache: new Map(), offline: false };
  let now = Date.parse("2026-10-28T20:30:00Z");
  let timerId = 0;
  let liveConfigCalls = 0;
  const el = id => {
    if (!elements.has(id)) elements.set(id, { textContent: "", disabled: false, dataset: {}, attributes: {},
      setAttribute(name, value) { this.attributes[name] = value; } });
    return elements.get(id);
  };
  const context = createRefresh({ state, el, fetch, clock: () => now,
    setTimeout: (fn, delay) => { timers.set(++timerId, { fn, delay }); return timerId; },
    clearTimeout: id => timers.delete(id), render: () => {}, setTimezone: () => {},
    syncLiveConfig: () => { liveConfigCalls++; },
  });
  const { refresh } = context;
  return { context, state, refresh, el, timers, advance: ms => { now += ms; }, liveConfigCalls: () => liveConfigCalls };
}

function accepted() {
  return { status: 202, json: async () => ({ accepted: true, requested_at: "2026-10-28T20:30:00Z", cooldown_seconds: 30 }) };
}

test("one request retries sources without claiming completion or restarting live video", async () => {
  let resolve;
  const requests = [];
  const h = harness((url, options) => { requests.push({ url, options }); return new Promise(done => { resolve = done; }); });
  const pending = h.context.requestSourceRefresh();
  assert.equal(h.el("refresh-sources").disabled, true);
  assert.equal(h.el("refresh-label").textContent, "Refreshing…");
  await h.context.requestSourceRefresh();
  assert.equal(requests.length, 1);
  resolve(accepted());
  await pending;
  assert.equal(requests[0].url, "/api/refresh");
  assert.equal(requests[0].options.method, "POST");
  assert.equal(requests[0].options.mode, "same-origin");
  assert.equal(requests[0].options.headers["X-Kiosk-Refresh"], "1");
  assert.equal(requests[0].options.body, undefined);
  assert.equal(h.refresh.awaiting, true);
  assert.doesNotMatch(h.el("refresh-status").textContent, /up to date/);
  assert.equal(h.liveConfigCalls(), 0);
  assert.ok([...h.timers.values()].some(timer => timer.delay === 0));
});

test("completion reports actual delayed sources, then clears when sources recover", async () => {
  const h = harness(async () => accepted());
  await h.context.requestSourceRefresh();
  h.state.dashboard.refresh = { in_progress: false, completed_at: "2026-10-28T20:29:00Z" };
  h.context.renderRefresh();
  assert.equal(h.refresh.awaiting, true, "an earlier refresh cannot complete this request");
  h.state.dashboard.cameras[0].stale = true;
  h.state.dashboard.refresh.completed_at = "2026-10-28T20:30:20Z";
  h.context.renderRefresh();
  assert.equal(h.refresh.awaiting, false);
  assert.match(h.el("refresh-status").textContent, /still unavailable/);
  assert.equal(h.el("refresh-status").dataset.state, "warning");
  h.state.dashboard.cameras[0].stale = false;
  h.context.renderRefresh();
  assert.match(h.el("refresh-status").textContent, /up to date/);
  assert.equal(h.el("refresh-sources").disabled, true, "cooldown remains after a quick refresh");
  h.advance(30000);
  h.context.renderRefresh();
  assert.equal(h.el("refresh-sources").disabled, false);
});

test("missing measurements prevent a successful all-sources result", async () => {
  const h = harness(async () => accepted());
  await h.context.requestSourceRefresh();
  h.state.dashboard.weather.dewpoint_f = null;
  h.state.dashboard.refresh.completed_at = "2026-10-28T20:30:20Z";
  h.context.renderRefresh();
  assert.match(h.el("refresh-status").textContent, /still unavailable/);
});

test("a delayed sky report prevents an all-sources success and clears after recovery", () => {
  const h = harness(async () => accepted());
  h.state.dashboard.conditions = { available: true, stale: true };
  assert.equal(sourcesNeedRefresh(h.state.dashboard), true);
  h.state.dashboard.conditions.stale = false;
  assert.equal(sourcesNeedRefresh(h.state.dashboard), false);
  h.state.dashboard.conditions.available = false;
  assert.equal(sourcesNeedRefresh(h.state.dashboard), true);
});

test("complete PDX fallback reports the missing primary rather than all sources healthy", async () => {
  const h = harness(async () => accepted());
  await h.context.requestSourceRefresh();
  h.state.dashboard.weather.fallback_active = true;
  h.state.dashboard.refresh.completed_at = "2026-10-28T20:30:20Z";
  h.context.renderRefresh();
  assert.equal(h.el("refresh-status").textContent, "Using PDX fallback · retrying Fremont Bridge automatically");
  assert.equal(h.el("refresh-status").dataset.state, "warning");
  assert.doesNotMatch(h.el("refresh-status").textContent, /up to date/);
  h.state.dashboard.weather.fallback_active = false;
  h.context.renderRefresh();
  assert.equal(h.el("refresh-status").textContent, "Sources checked · up to date");
  assert.equal(h.el("refresh-status").dataset.state, "ready");
});

test("PDX fallback does not hide other unavailable sources", async () => {
  const h = harness(async () => accepted());
  await h.context.requestSourceRefresh();
  h.state.dashboard.weather.fallback_active = true;
  h.state.dashboard.cameras[0].stale = true;
  h.state.dashboard.refresh.completed_at = "2026-10-28T20:30:20Z";
  h.context.renderRefresh();
  assert.equal(h.el("refresh-status").textContent, "Some sources still unavailable · retrying automatically");
});

test("rate limiting honors the server cooldown and does not start another request", async () => {
  let calls = 0;
  const h = harness(async () => { calls++; return { status: 429, json: async () => ({ retry_after_seconds: 12 }) }; });
  await h.context.requestSourceRefresh();
  assert.equal(h.refresh.awaiting, false);
  assert.equal(h.el("refresh-label").textContent, "Refresh (12s)");
  await h.context.requestSourceRefresh();
  assert.equal(calls, 1);
  h.advance(12000);
  h.context.renderRefresh();
  assert.equal(h.el("refresh-sources").disabled, false);
});

test("failed requests show an actionable error and permit a bounded retry", async () => {
  const h = harness(async () => { throw new Error("offline"); });
  await h.context.requestSourceRefresh();
  assert.match(h.el("refresh-status").textContent, /Could not request refresh/);
  assert.equal(h.el("refresh-status").dataset.state, "warning");
  assert.equal(h.refresh.requesting, false);
  h.advance(5000);
  h.context.renderRefresh();
  assert.equal(h.el("refresh-sources").disabled, false);
});

test("R shortcut ignores modifiers, held keys, and editable targets", async () => {
  let calls = 0;
  const h = harness(async () => { calls++; return accepted(); });
  for (const extra of [{ ctrlKey: true }, { altKey: true }, { metaKey: true }, { shiftKey: true },
    { repeat: true }, { defaultPrevented: true }, { target: { isContentEditable: true } },
    { target: { closest: () => ({ tagName: "INPUT" }) } }, { key: "F5" }]) {
    h.context.refreshShortcut({ key: "r", target: {}, preventDefault() { throw new Error("unexpected interception"); }, ...extra });
  }
  assert.equal(calls, 0);
  let prevented = false;
  h.context.refreshShortcut({ key: "r", target: {}, preventDefault() { prevented = true; } });
  await new Promise(setImmediate);
  assert.equal(calls, 1);
  assert.equal(prevented, true);
});

test("online recovery only retries sources that are stale or incomplete", async () => {
  let calls = 0;
  const h = harness(async () => { calls++; return accepted(); });
  h.context.recoverSources();
  await new Promise(setImmediate);
  assert.equal(calls, 0);
  h.state.dashboard.cameras[0].stale = true;
  h.context.recoverSources();
  await new Promise(setImmediate);
  assert.equal(calls, 1);
});

test("online recovery retries Fremont Bridge when complete PDX readings are in use", async () => {
  let calls = 0;
  const h = harness(async () => { calls++; return accepted(); });
  h.state.dashboard.weather.fallback_active = true;
  assert.equal(sourcesNeedRefresh(h.state.dashboard), true);
  assert.equal(sourcesNeedRefresh(h.state.dashboard, false), false);
  h.context.recoverSources();
  await new Promise(setImmediate);
  assert.equal(calls, 1);
  assert.equal(h.refresh.awaiting, true);
});

test("dashboard polling does not overlap and checks active source refreshes promptly", async () => {
  let resolve;
  let calls = 0;
  const h = harness(() => { calls++; return new Promise(done => { resolve = done; }); });
  const first = h.context.poll();
  await h.context.poll();
  assert.equal(calls, 1);
  h.state.dashboard.refresh.in_progress = true;
  resolve({ ok: true, json: async () => h.state.dashboard });
  await first;
  assert.ok([...h.timers.values()].some(timer => timer.delay === 1000));
});

test("button and shortcut retry sources, and opening a dialog prevents an accidental retry", async () => {
  const calls = [];
  const h = harness(async url => { calls.push(url); return accepted(); });
  const listeners = {};
  const events = { addEventListener(type, callback) { listeners[type] = callback; } };
  h.el("refresh-sources").addEventListener = events.addEventListener;
  h.context.connect(events, events);
  listeners.keydown({ key: "r", target: { closest: selector => selector === "dialog[open]" }, preventDefault: assert.fail });
  assert.deepEqual(calls, []);
  await listeners.click();
  assert.deepEqual(calls, ["/api/refresh"]);
  assert.equal(listeners.keydown, h.context.refreshShortcut);
  assert.equal(listeners.online, h.context.recoverSources);
});

test("losing the dashboard during refresh stops fast polling and cannot leave Refresh stuck", async () => {
  const dashboard = freshDashboard();
  dashboard.refresh = { in_progress: true, requested_at: "2026-10-28T20:30:00Z" };
  let disconnected = false;
  const h = harness(async url => {
    if (url === "/api/refresh") return accepted();
    if (disconnected) throw new Error("offline");
    return { ok: true, json: async () => dashboard };
  });
  await h.context.requestSourceRefresh();
  await h.context.poll();
  assert.deepEqual([...h.timers.values()].map(item => item.delay), [1000]);
  disconnected = true;
  await h.context.poll();
  assert.equal(h.state.offline, true);
  assert.deepEqual([...h.timers.values()].map(item => item.delay), [15000]);
  assert.match(h.el("refresh-status").textContent, /reconnecting/);
  h.advance(96000);
  h.context.tickRefresh();
  assert.equal(h.el("refresh-sources").disabled, false);
  assert.equal(h.el("refresh-label").textContent, "Refresh");
  assert.equal(h.el("refresh-status").dataset.state, "warning");
  disconnected = false;
  dashboard.refresh = { in_progress: false, completed_at: "2026-10-28T20:31:40Z" };
  await h.context.poll();
  assert.equal(h.el("refresh-status").textContent, "Sources checked · up to date");
});

test("another tab's stuck refresh is also bounded when the dashboard server responds", async () => {
  const dashboard = freshDashboard();
  dashboard.refresh = { in_progress: true, requested_at: "2026-10-28T20:30:00Z" };
  const h = harness(async () => ({ ok: true, json: async () => dashboard }));
  await h.context.poll();
  assert.equal(h.el("refresh-sources").disabled, true);
  h.advance(91000);
  await h.context.poll();
  assert.equal(h.el("refresh-sources").disabled, false);
  assert.match(h.el("refresh-status").textContent, /delayed/);
  assert.deepEqual([...h.timers.values()].map(item => item.delay), [15000]);
});
