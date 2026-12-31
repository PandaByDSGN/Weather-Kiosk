import { age as relativeAge, finite, setText, validDate } from "./ui.js";

const portlandMonthFormat = new Intl.DateTimeFormat("en-US", { timeZone: "America/Los_Angeles", month: "numeric" });
const alertFormat = new Intl.DateTimeFormat("en-US", {
  timeZone: "America/Los_Angeles", weekday: "short", hour: "numeric", minute: "2-digit", timeZoneName: "short",
});
const priority = { Extreme: 0, Severe: 1, Moderate: 2, Minor: 3, Unknown: 4 };

export function weatherScene(description) {
  const text = String(description || "").toLowerCase();
  if (/thunder|\btstorm\b/.test(text)) return "storm";
  if (/snow|sleet|ice pellets|freezing rain|freezing drizzle|wintry|hail/.test(text)) return "snow";
  if (/rain|drizzle|showers?/.test(text)) return "rain";
  if (/fog|mist/.test(text)) return "fog";
  if (/\bhaz[ey]\b/.test(text)) return "haze";
  if (/partly|mostly sunny|few clouds|scattered/.test(text)) return "partly-cloudy";
  if (/cloudy|overcast|broken clouds/.test(text)) return "cloudy";
  if (/clear|sunny|fair/.test(text)) return "clear";
  return null;
}

export function weatherPeriod(now = Date.now()) {
  // NOAA solar-position approximation; UTC makes this independent of the PC's timezone/DST.
  // https://gml.noaa.gov/grad/solcalc/solareqns.PDF
  const date = new Date(now);
  const year = date.getUTCFullYear();
  const yearStart = Date.UTC(year, 0, 1);
  const daysInYear = (Date.UTC(year + 1, 0, 1) - yearStart) / 86400000;
  const days = (now - yearStart) / 86400000;
  const gamma = 2 * Math.PI / daysInYear * (days - 0.5);
  const equation = 229.18 * (0.000075 + 0.001868 * Math.cos(gamma) - 0.032077 * Math.sin(gamma)
    - 0.014615 * Math.cos(2 * gamma) - 0.040849 * Math.sin(2 * gamma));
  const declination = 0.006918 - 0.399912 * Math.cos(gamma) + 0.070257 * Math.sin(gamma)
    - 0.006758 * Math.cos(2 * gamma) + 0.000907 * Math.sin(2 * gamma)
    - 0.002697 * Math.cos(3 * gamma) + 0.00148 * Math.sin(3 * gamma);
  const latitude = 45.529 * Math.PI / 180;
  const solarMinutes = date.getUTCHours() * 60 + date.getUTCMinutes() + date.getUTCSeconds() / 60
    + equation + 4 * -122.682;
  const hourAngle = (solarMinutes / 4 - 180) * Math.PI / 180;
  const cosineZenith = Math.sin(latitude) * Math.sin(declination)
    + Math.cos(latitude) * Math.cos(declination) * Math.cos(hourAngle);
  return cosineZenith > Math.cos(90.833 * Math.PI / 180) ? "day" : "night";
}

export function weatherSeason(now) {
  const month = Number(portlandMonthFormat.format(now));
  if (month <= 2 || month === 12) return "winter";
  if (month <= 5) return "spring";
  if (month <= 8) return "summer";
  return "fall";
}

function headline(item) {
  return item.headline || item.event || "Regional weather alert";
}

export function activeAlerts(items, now) {
  if (!Array.isArray(items)) return [];
  return items.filter(item => item && [item.ends, item.expires].every(value => !value || Date.parse(value) > now))
    .sort((a, b) => (priority[a.severity] ?? 4) - (priority[b.severity] ?? 4));
}

export function createWeather({
  state, el, document = globalThis.document, clock = Date.now, age = value => relativeAge(value, clock()),
  observationFormat = null,
}) {
  let clockFormat;
  let dateFormat;
  let currentTimezone;
  let clockMinute;
  let detailVersion;

  function setTimezone(timezone) {
    if (timezone === currentTimezone) return;
    try {
      clockFormat = new Intl.DateTimeFormat("en-US", { timeZone: timezone, hour: "numeric", minute: "2-digit", hour12: true });
      dateFormat = new Intl.DateTimeFormat("en-US", { timeZone: timezone, weekday: "long", month: "long", day: "numeric" });
      observationFormat = clockFormat;
      currentTimezone = timezone;
      clockMinute = undefined;
    } catch (_) { setTimezone("America/Los_Angeles"); }
  }
  function updateClock() {
    const now = new Date(clock());
    const timeNode = el("clock-time");
    // The watchdog reads this heartbeat even when the displayed time hasn't changed.
    timeNode.dateTime = now.toISOString();
    const minute = Math.floor(now.getTime() / 60000);
    if (minute === clockMinute) return;
    clockMinute = minute;
    const parts = clockFormat.formatToParts(now);
    const time = parts.filter(part => part.type !== "dayPeriod").map(part => part.value).join("").trim();
    const period = parts.find(part => part.type === "dayPeriod")?.value || "";
    const suffix = document.createElement("span");
    suffix.className = "clock-period";
    suffix.textContent = period;
    timeNode.replaceChildren(document.createTextNode(time), suffix);
    setText(el("clock-date"), dateFormat.format(now));
  }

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

  function headerWeatherImageError() {
    const image = el("weather-background-art");
    if (!image.dataset.scene) return;
    const failures = (Number(image.dataset.failures) || 0) + 1;
    image.dataset.failures = String(failures);
    image.dataset.retryAt = String(clock() + Math.min(300000, 60000 * 2 ** Math.min(failures - 1, 3)));
    image.hidden = true;
  }
  function renderHeaderWeather() {
    const report = state.dashboard?.conditions;
    const header = el("header-weather");
    const image = el("weather-background-art");
    const now = clock();
    const observed = validDate(report?.observed_at);
    const reportAge = observed ? now - observed.getTime() : Infinity;
    const current = Boolean(report?.available && !report.stale && !state.offline
      && reportAge >= -300000 && reportAge <= 7200000);
    const description = typeof report?.description === "string" ? report.description.trim() : "";
    const scene = current ? weatherScene(description) : null;
    const asset = scene ? `${scene}-${weatherSeason(now)}-${weatherPeriod(now)}` : "";
    header.dataset.state = current && description ? "current" : "unknown";
    const sameAsset = image.dataset.scene === asset;
    const retryAt = Number(image.dataset.retryAt) || 0;
    if (asset && (!sameAsset || (retryAt && now >= retryAt))) {
      if (!sameAsset) delete image.dataset.failures;
      delete image.dataset.retryAt;
      image.dataset.scene = asset;
      image.hidden = false;
      image.src = `/weather-backgrounds/${asset}.webp${image.dataset.failures ? `?retry=${image.dataset.failures}` : ""}`;
    } else if (!asset && image.dataset.scene) {
      image.hidden = true;
      image.removeAttribute("src");
      delete image.dataset.scene;
      delete image.dataset.retryAt;
      delete image.dataset.failures;
    }
    setText(el("header-weather-label"), current && description ? description
      : report ? "Conditions unavailable" : "Checking conditions");
    setText(el("header-weather-source"), current && description
      ? `${report.source_label || "NWS"} · ${observationFormat.format(observed)} · ${age(report.observed_at)}`
      : observed ? `Last report ${age(report.observed_at)} · checking again`
      : "Waiting for a weather report");
    header.title = current && description
      ? `${description} · ${report.station_label || "PDX airport"} · ${report.source_label || "NWS"}\nReported ${observed.toLocaleString("en-US", { timeZone: "America/Los_Angeles" })}\nIllustrative artwork, not a camera image`
      : "No current sky report available; checking automatically";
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
    const partial = Boolean(weather.available && (!hasTemperature || !finite(weather.relative_humidity_percent) || !finite(weather.dewpoint_f)));
    const fallback = Boolean(weather.fallback_active);
    const status = [stale ? "Delayed" : "", partial ? "Partial data" : "", fallback ? "Using PDX fallback" : ""].filter(Boolean).join(" · ");
    setText(el("weather-health"), status ? `${status}${checked ? ` · checked ${checked}` : ""}` : checked ? `Checked ${checked}` : "Waiting for observations");
    el("weather-health").style.color = stale || partial || fallback ? "var(--amber)" : "";
    const glyph = el("weather-glyph");
    glyph.hidden = weather.source_label === "ODOT";
    if (!glyph.hidden) weatherIcon(weather.description);
    setText(el("weather-location"), "OUTDOOR OBSERVATIONS");
    setText(el("weather-source"), `${weather.station_label || "PDX airport"} · ${weather.source_label || "NWS"}`);
  }

  function renderAlerts() {
    const alerts = state.dashboard?.alerts;
    const summary = el("alert-summary");
    const items = activeAlerts(alerts?.items, clock());
    const delayed = Boolean(alerts?.error || alerts?.stale || state.offline);
    const delayedText = "Alert check delayed · checking again automatically";
    if (items.length) {
      summary.dataset.state = /Extreme|Severe/i.test(items[0].severity || "") ? "warning" : "alert";
      const headlines = items.map(headline);
      if (delayed) headlines.push(delayedText);
      setText(el("alert-message"), headlines.join("\n"));
    } else if (alerts?.available && !delayed) {
      summary.dataset.state = "clear";
      setText(el("alert-message"), "No active weather alerts for the Portland area");
    } else {
      summary.dataset.state = "unknown";
      setText(el("alert-message"), alerts ? "Weather alerts unavailable · checking again automatically" : "Checking regional weather alerts");
    }
    const dialog = el("alert-details");
    el("open-alerts").hidden = !items.length;
    if (!dialog.open) return;
    if (!items.length) {
      dialog.close();
      return;
    }
    setText(el("alert-details-source"), delayed ? delayedText : "National Weather Service · Portland area");
    // Leave the reader's scroll position and selection alone between reports.
    const version = JSON.stringify(items);
    if (detailVersion === version) return;
    detailVersion = version;
    const sections = items.map(item => {
      const section = document.createElement("article");
      const heading = document.createElement("h3");
      heading.textContent = headline(item);
      section.append(heading);
      const until = Math.min(...[item.ends, item.expires].filter(Boolean).map(value => Date.parse(value)));
      if (finite(until)) {
        const time = document.createElement("time");
        time.dateTime = new Date(until).toISOString();
        time.textContent = "In effect until " + alertFormat.format(until);
        section.append(time);
      }
      const description = document.createElement("p");
      description.textContent = item.description || "No additional details were provided.";
      section.append(description);
      return section;
    });
    el("alert-details-list").replaceChildren(...sections);
  }

  function openAlerts() {
    const dialog = el("alert-details");
    if (dialog.open) return;
    dialog.showModal();
    renderAlerts();
    el("alert-details-list").scrollTop = 0;
  }

  return { setTimezone, updateClock, headerWeatherImageError, renderHeaderWeather, renderWeather, renderAlerts, openAlerts };
}
