// Optional local browser check. Serve simulated API data and repository assets only.
"use strict";
const { chromium } = require("playwright");
const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const cfg = require("../cameras.json");
const web = path.join(__dirname, "../web");

function sample() {
  const time = new Date().toISOString();
  const report = { available: true, observed_at: time, last_fetched_at: time, stale: false };
  return {
    location: cfg.location, generated_at: time, system: { uptime_seconds: 4512 },
    weather: { ...report, station_label: "Fremont Bridge", source_label: "ODOT", description: "Local observations",
      temperature_f: 52, relative_humidity_percent: 83, dewpoint_f: 47, wind_mph: 12, wind_direction: "NW",
      temperature_change_1h_f: 3, humidity_change_1h_pct: -4, dewpoint_change_1h_f: 1,
      temperature_high_24h_f: 61, temperature_low_24h_f: 39, history_samples_24h: 45 },
    conditions: { ...report, source_label: "NWS", description: "Partly Cloudy" },
    cameras: cfg.cameras.map((c, i) => ({ ...c, ...report, last_changed_at: time, image_url: "/fixture-" + i })),
    alerts: { ...report, items: Array.from({ length: 5 }, (_, i) => ({
      id: String(i), headline: "Example " + (i + 1) + " · Portland weather advisory for the central metro area through Saturday afternoon",
      severity: i === 0 ? "Severe" : "Moderate", description: "Full advisory content " + i,
    })) },
    refresh: { in_progress: false },
  };
}

async function check(browser, width, height, live = false) {
  const page = await browser.newPage({ viewport: { width, height } });
  page.setDefaultTimeout(6000);
  const errors = [];
  page.on("pageerror", error => errors.push(String(error)));
  page.on("console", event => { if (event.type() === "error") errors.push(event.text()); });
  await page.route("**/*", route => {
    const url = new URL(route.request().url());
    assert.equal(url.origin, "http://kiosk.test");
    const name = url.pathname;
    if (name === "/api/dashboard") return route.fulfill({ json: { ...sample(), live_camera: live ? cfg.live_camera : null } });
    if (live && name === "/vendor/hls.light.min.js") return route.fulfill({ contentType: "text/javascript",
      body: `window.Hls = class {
        static Events = { ERROR: "error", MANIFEST_PARSED: "ready" };
        static isSupported() { return true; }
        on() {}
        attachMedia(video) {
          Object.defineProperties(video, {
            currentTime: { get: () => performance.now() / 1000 },
            readyState: { value: 4 }, paused: { value: false },
            getVideoPlaybackQuality: { value: () => ({totalVideoFrames: Math.floor(performance.now()/40), droppedVideoFrames: 0}) },
          });
        }
        loadSource() {}
      };` });
    if (name === "/api/diagnostics") return route.fulfill({ json: { cpu_c: 51, available_mib: 264, uptime_seconds: 286185,
      throttle_flags: 0, network: { dns: true, connected: true } } });
    if (name === "/api/storage") return route.fulfill({ json: { limit_bytes: 536870912, remaining_bytes: 268435456, used_bytes: 268435456 } });
    if (name === "/api/snapshots") return route.fulfill({ json: { items: [], next_cursor: null } });
    if (name.startsWith("/fixture-")) return route.fulfill({ path: path.join(web, "weather-scenes", "clear-day.webp") });
    const asset = path.resolve(web, name === "/" ? "index.html" : name.slice(1));
    if (!asset.startsWith(web + path.sep) || !fs.existsSync(asset)) return route.abort();
    return route.fulfill({ path: asset });
  });
  await page.goto("http://kiosk.test/");
  await page.waitForFunction(() => document.querySelector("#select-camera").options.length === 8);
  assert.match(await page.textContent("#temperature-trend"), /3°/);
  assert.match(await page.textContent("#weather-range"), /Spread 5°F/);
  assert.match(await page.textContent("#sunrise"), /AM/);
  if (live) await page.waitForSelector('#live-video[data-playback-state="live"]');
  await page.selectOption("#select-camera", cfg.cameras[4].id);
  await page.waitForFunction(selector => document.querySelector(selector + " .camera-name").textContent === "Fremont Bridge",
    live ? "#secondary-camera-one" : "#hero-camera");
  const layout = await page.evaluate(() => {
    const message = document.getElementById("alert-message");
    const off = [...document.querySelectorAll(".condition-reading,.condition-description,.condition-source,.condition-wind,.rotation-controls,.refresh-controls,.alert-summary")]
      .filter(n => n.scrollWidth > n.clientWidth + 2).map(n => n.className);
    return { width: document.documentElement.scrollWidth, height: document.documentElement.scrollHeight,
      alerts: message.textContent.split("\n").length, clipped: message.scrollHeight > message.clientHeight + 1, off };
  });
  console.log(width, height, live ? "live" : "photos", layout);
  const out = process.env.KIOSK_SCREENSHOTS;
  if (out) await page.screenshot({ path: path.join(out, (live ? "live-" : "layout-") + width + ".png"), fullPage: true });
  assert.equal(layout.alerts, 5);
  assert.equal(layout.clipped, false);
  assert.ok(layout.width <= width);
  assert.deepEqual(layout.off, []);
  if (width === 1920) assert.ok(layout.height <= height);
  await page.click("#open-alerts");
  assert.match(await page.textContent("#alert-details-list"), /Full advisory content 4/);
  await page.keyboard.press("Escape");
  await page.keyboard.press("d");
  await page.waitForFunction(() => document.querySelector("#diag-cpu").textContent === "51 °C");
  assert.equal(await page.locator("#diag-cameras dd").count(), 8);
  assert.match(await page.textContent("#diag-network"), /Reachable/);
  if (out) await page.screenshot({ path: path.join(out, "diagnostics-" + width + ".png") });
  await page.check("#dim-overnight");
  await page.keyboard.press("d");
  await page.waitForSelector("#diagnostics", { state: "hidden" });
  await page.click("#open-gallery");
  await page.waitForFunction(() => document.querySelector("#gallery-space").textContent.includes("256 MiB"));
  await page.keyboard.press("Escape");
  await page.reload();
  await page.waitForFunction(() => document.querySelector("#dim-overnight").checked);
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch({ headless: true, executablePath: process.env.KIOSK_BROWSER || undefined });
  try {
    for (const [width, height] of [[1920, 1080], [1366, 768], [960, 800], [390, 844]]) await check(browser, width, height);
    for (const [width, height] of [[1920, 1080], [1366, 768], [960, 800], [390, 844]]) await check(browser, width, height, true);
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
