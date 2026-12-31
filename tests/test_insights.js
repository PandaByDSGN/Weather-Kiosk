"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const ui = import("../web/insights.js");

test("sunrise and sunset stay on Portland's local day across both DST transitions", async () => {
  const { sunTimes } = await ui;
  for (const day of ["2026-03-08", "2026-11-01", "2026-06-21", "2026-12-21"]) {
    const x = sunTimes(Date.parse(day + "T09:00:00Z"));
    assert.deepEqual(x, sunTimes(Date.parse(day + "T23:59:00Z")));
    assert.ok(x.sunrise >= Date.parse(day + "T12:00:00Z") && x.sunrise < Date.parse(day + "T17:00:00Z"));
    const hours = (x.sunset - x.sunrise) / 3600000;
    assert.ok(hours > 8 && hours < 16.5);
    if (day.endsWith("06-21")) assert.ok(hours > 15);
    if (day.endsWith("12-21")) assert.ok(hours < 9);
  }
  assert.deepEqual(sunTimes(Date.parse("2026-12-12T05:00Z")), sunTimes(Date.parse("2026-12-11T20:00Z")));
});

test("optional dimming uses Portland time, independent of browser timezone", async () => {
  const { nightHours } = await ui;
  for (const [date, dim] of [["2026-12-11T05:59Z", false], ["2026-12-11T06:00Z", true],
    ["2026-12-11T14:00Z", false], ["2026-06-01T05:00Z", true], ["2026-06-01T13:00Z", false]]) {
    assert.equal(nightHours(Date.parse(date)), dim);
  }
});

test("summary preserves zero values, suppresses missing readings, and labels humidity in points", async () => {
  const { readingSummary, trend } = await ui;
  assert.equal(readingSummary({ temperature_f: 30, dewpoint_f: null }), "");
  assert.equal(readingSummary({ temperature_high_24h_f: 12, temperature_low_24h_f: 0, temperature_f: 0, dewpoint_f: -3 }),
    "24h high 12° · low 0°  ·  Spread 3°F");
  assert.equal(trend(null, "°"), "");
  assert.equal(trend(-5, " pp"), "↓ 5 pp · 1 hr");
  assert.equal(trend(0, "°"), "Steady · 1 hr");
});

test("diagnostics distinguish unknown, unavailable, delayed and fallback reports", async () => {
  const { sourceStatus, powerStatus, duration, storageLabel } = await ui;
  const source = { available: true, observed_at: new Date().toISOString() };
  assert.deepEqual(sourceStatus({ ...source, display_unavailable: true }, false, true), ["Unavailable", true]);
  assert.equal(sourceStatus(source, true)[0], "Delayed · just now");
  assert.equal(sourceStatus({ ...source, fallback_active: true }, false)[0], "Fallback · just now");
  assert.equal(duration(95000), "1d 2h");
  assert.equal(powerStatus(null), "Unavailable");
  assert.equal(powerStatus(0), "Normal");
  assert.match(powerStatus(4), /Throttled/);
  assert.match(powerStatus(65536), /past warning/);
  assert.match(storageLabel({ limit_bytes: 512 * 1048576, remaining_bytes: 0 }), /full/);
});
