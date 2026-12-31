"use strict";

const assert = require("node:assert/strict");
const test = require("node:test");

let createWeather, weatherScene, weatherPeriod;
test.before(async () => {
  ({ createWeather, weatherScene, weatherPeriod } = await import("../web/weather.js"));
});

function harness(report = {}, offline = false, instant = "2026-11-13T04:00:00Z") {
  let now = Date.parse(instant);
  const elements = new Map();
  const el = id => {
    if (!elements.has(id)) {
      const node = { textContent: "", dataset: {}, hidden: true, requests: [],
        removeAttribute(name) { delete this[name]; } };
      Object.defineProperty(node, "src", { configurable: true,
        get() { return this.url; }, set(value) { this.url = value; this.requests.push(value); } });
      elements.set(id, node);
    }
    return elements.get(id);
  };
  const state = { dashboard: { conditions: { available: true, stale: false,
    description: "Light Rain", observed_at: new Date(now - 420000).toISOString(),
    station_label: "PDX airport", source_label: "NWS", ...report } }, offline };
  const context = createWeather({ state, el, clock: () => now,
    observationFormat: { format: date => date.toISOString() }, age: () => "7m ago" });
  return { context, state, el, render: () => context.renderHeaderWeather(),
    advance: ms => { now += ms; } };
}

test("reported weather selects the matching scene with precipitation priority", () => {
  const examples = {
    "Fair": "clear", "Clear": "clear", "Partly Cloudy": "partly-cloudy",
    "A Few Clouds": "partly-cloudy", "Mostly Sunny": "partly-cloudy", "Mostly Cloudy": "cloudy", "Overcast": "cloudy",
    "Light Rain and Fog/Mist": "rain", "Drizzle": "rain", "Fog/Mist": "fog",
    "Haze": "haze", "Hazy": "haze", "Haze and Cloudy": "haze", "Rain and Haze": "rain",
    "Rain/Snow": "snow", "Light Freezing Rain": "snow", "Ice Pellets": "snow",
    "Thunderstorm Rain": "storm", "Thunderstorm in Vicinity": "storm",
  };
  for (const [description, scene] of Object.entries(examples)) {
    assert.equal(weatherScene(description), scene, description);
  }
  for (const description of ["", "Local observations", "Conditions unavailable", "Smoke", null]) {
    assert.equal(weatherScene(description), null, String(description));
  }
});

test("solar day/night follows Portland's seasons and works across DST and leap years", () => {
  for (const [instant, expected] of [
    ["2026-11-13T03:00:00Z", "night"], // 7 PM PST
    ["2026-06-13T02:00:00Z", "day"],   // 7 PM PDT
    ["2026-11-12T20:00:00Z", "day"],   // Noon PST
    ["2026-06-13T10:00:00Z", "night"], // 3 AM PDT
    ["2026-03-08T10:00:00Z", "night"], // DST change
    ["2028-02-29T20:00:00Z", "day"],
  ]) assert.equal(weatherPeriod(Date.parse(instant)), expected, instant);
});

test("every supported condition loads just the matching seasonal day or night image", () => {
  const descriptions = {
    clear: "Clear",
    "partly-cloudy": "Partly Cloudy",
    cloudy: "Overcast",
    rain: "Light Rain",
    snow: "Snow",
    fog: "Fog/Mist",
    haze: "Haze",
    storm: "Thunderstorm Rain",
  };
  for (const [date, season, offset] of [
    ["2026-04-15", "spring", "-07:00"],
    ["2026-07-15", "summer", "-07:00"],
    ["2026-11-19", "fall", "-08:00"],
    ["2026-01-15", "winter", "-08:00"],
  ]) {
    for (const [time, period] of [["12:30:00", "day"], ["23:30:00", "night"]]) {
      for (const [condition, description] of Object.entries(descriptions)) {
        const h = harness({ description }, false, `${date}T${time}${offset}`);
        h.render();
        h.render();
        assert.deepEqual(h.el("weather-background-art").requests,
          [`/weather-backgrounds/${condition}-${season}-${period}.webp`]);
        assert.equal(h.el("header-weather-label").textContent, description);
      }
    }
  }
});

test("an open kiosk changes seasons at Portland midnight while the same report is fresh", () => {
  for (const [instant, expiring, starting] of [
    ["2026-03-01T07:59:59Z", "winter", "spring"],
    ["2026-06-01T06:59:59Z", "spring", "summer"],
    ["2026-09-01T06:59:59Z", "summer", "fall"],
    ["2026-12-01T07:59:59Z", "fall", "winter"],
  ]) {
    const h = harness({ description: "Fog/Mist" }, false, instant);
    h.render();
    h.advance(1000);
    h.render();
    assert.deepEqual(h.el("weather-background-art").requests,
      [expiring, starting].map(season => `/weather-backgrounds/fog-${season}-night.webp`));
  }
});

test("a fresh separate PDX report shows its condition, source, time, and one local still", () => {
  const h = harness();
  h.state.dashboard.weather = { source_label: "ODOT", description: "Local observations" };
  h.render();
  assert.equal(h.el("header-weather").dataset.state, "current");
  assert.equal(h.el("header-weather-label").textContent, "Light Rain");
  assert.match(h.el("header-weather-source").textContent, /^NWS · 2026-11-13T03:53:00.000Z · 7m ago$/);
  assert.equal(h.el("weather-background-art").src, "/weather-backgrounds/rain-fall-night.webp");
  assert.equal(h.el("weather-background-art").hidden, false);
  assert.match(h.el("header-weather").title, /PDX airport/);
  assert.match(h.el("header-weather").title, /Illustrative artwork/);
  h.render();
  assert.equal(h.el("weather-background-art").requests.length, 1, "polling must not reload the same bitmap");
});

test("stale, unavailable, invalid, future, and offline reports use a neutral header", () => {
  for (const report of [{ stale: true }, { available: false }, { observed_at: null },
    { observed_at: "bad" }, { observed_at: "2026-11-13T04:30:00Z" },
    { observed_at: "2026-11-13T01:59:00Z" }]) {
    const h = harness(report);
    h.render();
    assert.equal(h.el("header-weather").dataset.state, "unknown");
    assert.equal(h.el("header-weather-label").textContent, "Conditions unavailable");
    assert.equal(h.el("weather-background-art").requests.length, 0);
  }
  const offline = harness({}, true);
  offline.render();
  assert.equal(offline.el("header-weather").dataset.state, "unknown");
});

test("cached reports age out locally even when the last API response was fresh", () => {
  const h = harness();
  h.render();
  h.advance(2 * 60 * 60 * 1000);
  h.render();
  assert.equal(h.el("weather-background-art").hidden, true);
  assert.equal(h.el("weather-background-art").src, undefined);
  assert.equal(h.el("weather-background-art").dataset.scene, undefined);
  assert.equal(h.el("header-weather-label").textContent, "Conditions unavailable");
});

test("a missing report stays neutral without borrowing ODOT measurements", () => {
  const h = harness();
  h.state.dashboard = { weather: { available: true, temperature_f: 40,
    relative_humidity_percent: 100, description: "Local observations" } };
  h.render();
  assert.equal(h.el("header-weather-label").textContent, "Checking conditions");
  assert.equal(h.el("weather-background-art").requests.length, 0);
});

test("an unsupported but current report keeps its exact description without fabricated artwork", () => {
  const h = harness({ description: "Smoke" });
  h.render();
  assert.equal(h.el("header-weather-label").textContent, "Smoke");
  assert.equal(h.el("weather-background-art").requests.length, 0);
});

test("a failed bitmap retries the same scene after a bounded backoff", () => {
  const h = harness();
  h.render();
  h.context.headerWeatherImageError();
  h.render();
  assert.equal(h.el("weather-background-art").hidden, true);
  assert.equal(h.el("weather-background-art").requests.length, 1);
  h.advance(60000);
  h.render();
  assert.equal(h.el("weather-background-art").src, "/weather-backgrounds/rain-fall-night.webp?retry=1");
  assert.equal(h.el("weather-background-art").hidden, false);
  h.context.headerWeatherImageError();
  h.advance(60000);
  h.render();
  assert.equal(h.el("weather-background-art").requests.length, 2, "a repeated failure backs off for two minutes");
  h.advance(60000);
  h.render();
  assert.equal(h.el("weather-background-art").src, "/weather-backgrounds/rain-fall-night.webp?retry=2");
});

test("a new condition can recover immediately after a failed bitmap", () => {
  const h = harness();
  h.render();
  h.context.headerWeatherImageError();
  h.state.dashboard.conditions.description = "Snow";
  h.render();
  assert.equal(h.el("weather-background-art").src, "/weather-backgrounds/snow-fall-night.webp");
  assert.equal(h.el("weather-background-art").hidden, false);
});
