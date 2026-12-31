"use strict";

const assert = require("node:assert/strict");
const test = require("node:test");

let createWeather;
test.before(async () => {
  ({ createWeather } = await import("../web/weather.js"));
});

function render(overrides = {}, offline = false) {
  const elements = new Map();
  const el = id => {
    if (!elements.has(id)) elements.set(id, { textContent: "", style: {}, dataset: {} });
    return elements.get(id);
  };
  const weather = { available: true, temperature_f: 60, relative_humidity_percent: 47,
    dewpoint_f: 40, observed_at: "2026-10-23T00:53:00Z", last_fetched_at: "2026-10-23T01:20:00Z",
    ...overrides };
  const context = createWeather({ state: { dashboard: { weather }, offline }, el,
    observationFormat: { format: date => date.toISOString() }, age: () => "1m ago",
  });
  context.renderWeather();
  el.updateWeather = values => {
    Object.assign(weather, values);
    context.renderWeather();
  };
  return el;
}

test("missing readings display dashes and an amber Partial data status", () => {
  const el = render({ relative_humidity_percent: null, dewpoint_f: null });
  assert.equal(el("temperature").textContent, "60");
  assert.equal(el("humidity").textContent, "--");
  assert.equal(el("dew-point").textContent, "--");
  assert.equal(el("weather-health").textContent, "Partial data · checked 1m ago");
  assert.equal(el("weather-health").style.color, "var(--amber)");
});

test("each missing measurement marks a recent observation as partial", () => {
  for (const key of ["temperature_f", "relative_humidity_percent", "dewpoint_f"]) {
    assert.match(render({ [key]: null })("weather-health").textContent, /Partial data/);
  }
});

test("stale partial readings disclose both problems", () => {
  assert.equal(render({ stale: true, dewpoint_f: null })("weather-health").textContent,
    "Delayed · Partial data · checked 1m ago");
});

test("complete zero readings stay valid and healthy", () => {
  const el = render({ temperature_f: 0, relative_humidity_percent: 0, dewpoint_f: 0 });
  for (const id of ["temperature", "humidity", "dew-point"]) assert.equal(el(id).textContent, "0");
  assert.equal(el("weather-health").textContent, "Checked 1m ago");
  assert.equal(el("weather-health").style.color, "");
  assert.equal(el("weather-glyph").hidden, false);
});

test("offline complete readings remain marked delayed", () => {
  const el = render({}, true);
  assert.equal(el("weather-health").textContent, "Delayed · checked 1m ago");
  assert.equal(el("weather-health").style.color, "var(--amber)");
});

test("Fremont Bridge primary readings show the ODOT station and its observation time", () => {
  const el = render({ temperature_f: 52, relative_humidity_percent: 83, dewpoint_f: 47,
    station_label: "Fremont Bridge", source_label: "ODOT", description: "Local observations",
    fallback_active: false, observed_at: "2026-10-28T20:45:00Z" });
  assert.equal(el("weather-source").textContent, "Fremont Bridge · ODOT");
  assert.equal(el("weather-description").textContent, "Local observations");
  assert.equal(el("temperature").textContent, "52");
  assert.equal(el("humidity").textContent, "83");
  assert.equal(el("dew-point").textContent, "47");
  assert.equal(el("weather-observed").textContent, "Observed at 2026-10-28T20:45:00.000Z · 1m ago");
  assert.equal(el("weather-health").textContent, "Checked 1m ago");
  assert.equal(el("weather-health").style.color, "");
  assert.equal(el("weather-glyph").hidden, true);
});

test("PDX fallback is visibly identified and retains its own readings and timestamp", () => {
  for (const source of ["NWS", "NWS METAR"]) {
    const el = render({ temperature_f: 55, relative_humidity_percent: 72, dewpoint_f: 46,
      station_label: "PDX airport", source_label: source, fallback_active: true,
      primary_station_label: "Fremont Bridge", fallback_reason: "internal provider error",
      observed_at: "2026-10-28T19:53:00Z" });
    assert.equal(el("weather-source").textContent, `PDX airport · ${source}`);
    assert.equal(el("temperature").textContent, "55");
    assert.equal(el("humidity").textContent, "72");
    assert.equal(el("dew-point").textContent, "46");
    assert.equal(el("weather-observed").textContent, "Observed at 2026-10-28T19:53:00.000Z · 1m ago");
    assert.equal(el("weather-health").textContent, "Using PDX fallback · checked 1m ago");
    assert.equal(el("weather-health").style.color, "var(--amber)");
    assert.equal(el("weather-glyph").hidden, false);
    assert.doesNotMatch(el("weather-health").textContent, /internal provider error/);
  }
});

test("fallback status preserves partial and offline warnings", () => {
  const el = render({ station_label: "PDX airport", source_label: "NWS", fallback_active: true,
    dewpoint_f: null }, true);
  assert.equal(el("weather-health").textContent,
    "Delayed · Partial data · Using PDX fallback · checked 1m ago");
  assert.equal(el("dew-point").textContent, "--");
  assert.equal(el("weather-health").style.color, "var(--amber)");
});

test("weather glyph follows source changes without implying ODOT sky conditions", () => {
  const el = render({ source_label: "ODOT", description: "Local observations" });
  assert.equal(el("weather-glyph").hidden, true);
  el.updateWeather({ source_label: "NWS METAR", description: "mostly cloudy", fallback_active: true });
  assert.equal(el("weather-glyph").hidden, false);
  el.updateWeather({ source_label: "ODOT", description: "Local observations", fallback_active: false });
  assert.equal(el("weather-glyph").hidden, true);
});

function alertHarness(items) {
  let now = Date.parse("2026-12-11T18:00:00Z");
  const alerts = { items, available: true, stale: false };
  const state = { dashboard: { alerts }, offline: false };
  const nodes = new Map();
  function node(tag) {
    return {
      tag, textContent: "", dataset: {}, children: [], open: false,
      append(...children) { this.children.push(...children); },
      replaceChildren(...children) { this.children = children; },
      showModal() { this.open = true; }, close() { this.open = false; },
    };
  }
  function el(id) {
    if (!nodes.has(id)) nodes.set(id, node(id));
    return nodes.get(id);
  }
  const document = { createElement: node, createTextNode: value => ({ textContent: value }) };
  const weather = createWeather({ state, el, document, clock: () => now });
  return { state, alerts, el, weather, advance: ms => { now += ms; } };
}

test("a failed alert check immediately distinguishes unknown from confirmed empty", () => {
  const h = alertHarness([]);
  h.weather.renderAlerts();
  assert.equal(h.el("alert-summary").dataset.state, "clear");
  h.alerts.error = "Provider unavailable";
  h.weather.renderAlerts();
  assert.equal(h.el("alert-summary").dataset.state, "unknown");
  assert.match(h.el("alert-message").textContent, /unavailable/);
  assert.equal(h.el("open-alerts").hidden, true);
  h.alerts.items.push({ headline: "Gale watch" });
  h.weather.renderAlerts();
  assert.equal(h.el("alert-message").textContent, "Gale watch\nAlert check delayed · checking again automatically");
});

test("all headlines stay severity ordered and the dialog shows current descriptions as plain text", () => {
  const items = [
    { headline: "Minor", severity: "Minor", ends: "2026-12-11T18:03:00Z" },
    { headline: "Flood", severity: "Severe", expires: "2026-12-11T18:01:00Z", description: "A <b>warning</b>\nTwo lines" },
    { event: "Wind", severity: "Moderate", ends: "2026-12-11T18:02:00Z" },
    { headline: "Expired", severity: "Extreme", ends: "2026-12-11T18:00:00Z" },
    { headline: "Expired early", severity: "Extreme", expires: "2026-12-11T17:59:59Z", ends: "2026-12-11T19:00:00Z" },
  ];
  const h = alertHarness(items);
  h.weather.renderAlerts();
  assert.equal(h.el("alert-message").textContent, "Flood\nWind\nMinor");
  assert.equal(items[0].headline, "Minor", "sorting must not mutate the response");
  assert.equal(h.el("alert-summary").dataset.state, "warning");
  assert.equal(h.el("open-alerts").hidden, false);
  const list = h.el("alert-details-list");
  assert.equal(list.children.length, 0);
  h.weather.openAlerts();
  const sections = list.children;
  assert.equal(sections.length, 3);
  assert.equal(sections[0].children[2].textContent, items[1].description);
  assert.equal(sections[0].children[2].innerHTML, undefined);
  assert.equal(sections[0].children[1].dateTime, "2026-12-11T18:01:00.000Z");
  h.weather.renderAlerts();
  assert.equal(list.children, sections, "avoid rebuilding the reader during polling");
  h.state.offline = true;
  h.advance(60000);
  h.weather.renderAlerts();
  assert.equal(list.children.length, 2);
  assert.match(h.el("alert-details-source").textContent, /delayed/);
  h.advance(120000);
  h.weather.renderAlerts();
  assert.equal(h.el("alert-details").open, false);
  assert.equal(h.el("open-alerts").hidden, true);
  assert.equal(h.el("alert-summary").dataset.state, "unknown");
});

test("the watchdog timestamp advances each second without rebuilding the clock within a minute", () => {
  const h = alertHarness([]);
  h.weather.setTimezone("America/Los_Angeles");
  h.weather.updateClock();
  const clock = h.el("clock-time");
  const children = clock.children;
  const before = Date.parse(clock.dateTime);
  h.advance(1000);
  h.weather.updateClock();
  assert.equal(Date.parse(clock.dateTime), before + 1000);
  assert.equal(clock.children, children);
});
