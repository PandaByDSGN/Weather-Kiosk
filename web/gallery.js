import { sameOriginUrl, setText, validDate } from "./ui.js";

const galleryDateFormat = new Intl.DateTimeFormat("en-US", { timeZone: "America/Los_Angeles",
  year: "numeric", month: "short", day: "numeric", hour: "numeric", minute: "2-digit", second: "2-digit", timeZoneName: "short" });

export function createGallery({
  el, document = globalThis.document, location = globalThis.location, fetch = globalThis.fetch,
  setTimeout = globalThis.setTimeout, clearTimeout = globalThis.clearTimeout,
}) {
  const gallery = { items: [], cursors: [null], page: 0, nextCursor: null, selected: -1,
    busy: false, error: "", request: 0, controller: null, returnFocus: null };

  function galleryUrl(value) {
    if (typeof value !== "string" || !value || value.length > 1200) throw new Error("The saved photo list is not available · try again");
    return sameOriginUrl(value, location, "The saved photo list contains an invalid link");
  }
  function galleryTime(value) {
    const date = validDate(value);
    return date ? galleryDateFormat.format(date) : "Date unavailable";
  }
  function galleryItems(value) {
    if (!Array.isArray(value)) throw new Error("The saved photo list is not available · try again");
    return value.slice(0, 12).map(item => {
      if (!item || typeof item.filename !== "string" || item.filename.length > 240
          || !/^[a-z0-9._-]+\.jpg$/i.test(item.filename)) throw new Error("The saved photo list is not available · try again");
      const date = validDate(item.captured_at);
      return { filename: item.filename, camera_name: String(item.camera_name || item.camera_id || "Saved view").slice(0, 120),
        captured_at: date ? date.toISOString() : null, url: galleryUrl(item.url),
        thumbnail_url: galleryUrl(item.thumbnail_url), view_url: galleryUrl(item.view_url) };
    });
  }
  function galleryItemButton(item, index) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "gallery-item";
    button.dataset.filename = item.filename;
    button.setAttribute("aria-label", `View ${item.camera_name}, captured ${galleryTime(item.captured_at)}`);
    const thumbnail = document.createElement("span");
    thumbnail.className = "gallery-thumb";
    const image = document.createElement("img");
    image.alt = "";
    image.loading = "lazy";
    image.decoding = "async";
    image.width = 320;
    image.height = 240;
    const placeholder = document.createElement("span");
    placeholder.className = "gallery-thumb-placeholder";
    placeholder.textContent = "Preview unavailable";
    placeholder.hidden = true;
    image.addEventListener("error", () => { image.hidden = true; placeholder.hidden = false; });
    image.src = item.thumbnail_url;
    thumbnail.append(image, placeholder);
    const copy = document.createElement("span");
    copy.className = "gallery-item-copy";
    const name = document.createElement("span");
    name.className = "gallery-item-name";
    name.textContent = item.camera_name;
    const time = document.createElement("time");
    time.className = "gallery-item-time";
    if (item.captured_at) time.dateTime = item.captured_at;
    time.textContent = galleryTime(item.captured_at);
    copy.append(name, time);
    button.append(thumbnail, copy);
    button.addEventListener("click", () => showGalleryPhoto(index));
    return button;
  }
  function renderGalleryPage() {
    el("gallery-browser").hidden = false;
    el("gallery-detail").hidden = true;
    el("gallery-pagination").hidden = gallery.page === 0 && !gallery.nextCursor;
    el("gallery-grid").setAttribute("aria-busy", String(gallery.busy));
    el("gallery-status").dataset.state = gallery.error ? "error" : "ready";
    setText(el("gallery-status"), gallery.busy ? "Loading saved photos…" : gallery.error
      || (gallery.items.length ? `${gallery.items.length} saved photo${gallery.items.length === 1 ? "" : "s"}`
        : gallery.page ? "No photos on this page." : "No saved photos yet. Use the camera button on any view to save one."));
    el("gallery-retry").hidden = !gallery.error;
    el("gallery-grid").replaceChildren(...gallery.items.map(galleryItemButton));
    el("gallery-previous-page").disabled = gallery.busy || gallery.page === 0;
    el("gallery-next-page").disabled = gallery.busy || !gallery.nextCursor;
    setText(el("gallery-page-label"), `Page ${gallery.page + 1}`);
  }
  async function loadGalleryPage(page, focusGrid = false) {
    const dialog = el("snapshot-gallery");
    if (!dialog.open) return;
    const request = ++gallery.request;
    gallery.controller?.abort();
    const controller = new AbortController();
    gallery.controller = controller;
    gallery.busy = true;
    gallery.error = "";
    gallery.items = [];
    gallery.page = page;
    gallery.nextCursor = null;
    gallery.selected = -1;
    el("gallery-photo").removeAttribute("src");
    el("gallery-photo").hidden = true;
    renderGalleryPage();
    const timeout = setTimeout(() => controller.abort(), 15000);
    try {
      const cursor = gallery.cursors[page];
      const response = await fetch(`/api/snapshots${cursor ? `?before=${encodeURIComponent(cursor)}` : ""}`,
        { mode: "same-origin", cache: "no-store", signal: controller.signal });
      const result = await response.json();
      if (request !== gallery.request || !dialog.open) return;
      if (!response.ok) throw new Error(typeof result?.error === "string" ? result.error.slice(0, 240) : "Could not load saved photos · try again");
      const items = galleryItems(result?.items);
      const next = result?.next_cursor;
      if (next != null && (typeof next !== "string" || next.length > 240 || !next)) throw new Error("The saved photo list is not available · try again");
      gallery.items = items;
      gallery.nextCursor = items.length ? next || null : null;
    } catch (error) {
      if (request !== gallery.request || !dialog.open) return;
      gallery.error = error.name === "AbortError" ? "Loading photos timed out · try again"
        : ["TypeError", "SyntaxError"].includes(error.name) ? "Could not load saved photos · try again"
        : error.message || "Could not load saved photos · try again";
    } finally {
      clearTimeout(timeout);
      if (request === gallery.request && dialog.open) {
        gallery.busy = false;
        gallery.controller = null;
        renderGalleryPage();
        if (focusGrid) (el("gallery-grid").querySelector("button") || el(gallery.error ? "gallery-retry" : "gallery-close")).focus({ preventScroll: true });
      }
    }
  }
  function openGallery() {
    const dialog = el("snapshot-gallery");
    if (dialog.open) return;
    gallery.returnFocus = document.activeElement;
    gallery.cursors = [null];
    gallery.page = 0;
    gallery.selected = -1;
    dialog.showModal();
    el("open-gallery").setAttribute("aria-expanded", "true");
    el("gallery-close").focus({ preventScroll: true });
    loadGalleryPage(0);
  }
  function finishGalleryClose() {
    gallery.request++;
    gallery.controller?.abort();
    gallery.controller = null;
    gallery.busy = false;
    gallery.items = [];
    gallery.cursors = [null];
    gallery.selected = -1;
    gallery.nextCursor = null;
    el("gallery-grid").replaceChildren();
    el("gallery-photo").removeAttribute("src");
    el("gallery-photo").hidden = true;
    el("gallery-download").removeAttribute("href");
    el("open-gallery").setAttribute("aria-expanded", "false");
    const target = gallery.returnFocus?.isConnected ? gallery.returnFocus : el("open-gallery");
    target.focus({ preventScroll: true });
  }
  function nextGalleryPage() {
    if (gallery.busy || !gallery.nextCursor) return;
    gallery.cursors[gallery.page + 1] = gallery.nextCursor;
    gallery.cursors.length = gallery.page + 2;
    loadGalleryPage(gallery.page + 1, true);
  }
  function previousGalleryPage() {
    if (!gallery.busy && gallery.page > 0) loadGalleryPage(gallery.page - 1, true);
  }
  function showGalleryPhoto(index, focusBack = true) {
    if (!el("snapshot-gallery").open || gallery.busy || !Number.isInteger(index) || index < 0 || index >= gallery.items.length) return;
    const item = gallery.items[index];
    gallery.selected = index;
    el("gallery-browser").hidden = true;
    el("gallery-pagination").hidden = true;
    el("gallery-detail").hidden = false;
    const photo = el("gallery-photo");
    photo.hidden = true;
    photo.removeAttribute("src");
    photo.dataset.filename = item.filename;
    photo.alt = `${item.camera_name}, captured ${galleryTime(item.captured_at)}`;
    el("gallery-photo-status").hidden = false;
    setText(el("gallery-photo-status"), "Loading photo…");
    setText(el("gallery-photo-title"), item.camera_name);
    setText(el("gallery-photo-time"), `Captured ${galleryTime(item.captured_at)}`);
    el("gallery-photo-time").dateTime = item.captured_at || "";
    el("gallery-download").href = item.url;
    el("gallery-download").download = item.filename;
    el("gallery-download").setAttribute("aria-label", `Download saved picture of ${item.camera_name}`);
    el("gallery-previous-photo").disabled = index === 0;
    el("gallery-next-photo").disabled = index === gallery.items.length - 1;
    photo.src = item.view_url;
    if (focusBack) el("gallery-back").focus({ preventScroll: true });
  }
  function showGalleryGrid() {
    const filename = gallery.items[gallery.selected]?.filename;
    gallery.selected = -1;
    el("gallery-photo").removeAttribute("src");
    el("gallery-photo").hidden = true;
    el("gallery-browser").hidden = false;
    el("gallery-pagination").hidden = gallery.page === 0 && !gallery.nextCursor;
    el("gallery-detail").hidden = true;
    const button = Array.from(el("gallery-grid").querySelectorAll("button")).find(item => item.dataset.filename === filename);
    (button || el("gallery-close")).focus({ preventScroll: true });
  }
  function galleryPhotoLoaded() {
    if (!el("snapshot-gallery").open || gallery.selected < 0) return;
    el("gallery-photo").hidden = false;
    el("gallery-photo-status").hidden = true;
  }
  function galleryPhotoFailed() {
    if (!el("snapshot-gallery").open || gallery.selected < 0) return;
    el("gallery-photo").hidden = true;
    el("gallery-photo-status").hidden = false;
    setText(el("gallery-photo-status"), "Could not display this photo · try Download");
  }
  function galleryKeydown(event) {
    if (gallery.selected < 0 || event.altKey || event.ctrlKey || event.metaKey) return;
    const next = event.key === "ArrowLeft" ? gallery.selected - 1 : event.key === "ArrowRight" ? gallery.selected + 1 : null;
    if (next != null) { event.preventDefault(); showGalleryPhoto(next, false); }
  }

  el("open-gallery").addEventListener("click", openGallery);
  el("gallery-close").addEventListener("click", () => el("snapshot-gallery").close());
  el("snapshot-gallery").addEventListener("close", finishGalleryClose);
  el("snapshot-gallery").addEventListener("keydown", galleryKeydown);
  el("gallery-previous-page").addEventListener("click", previousGalleryPage);
  el("gallery-next-page").addEventListener("click", nextGalleryPage);
  el("gallery-retry").addEventListener("click", () => loadGalleryPage(gallery.page, true));
  el("gallery-back").addEventListener("click", showGalleryGrid);
  el("gallery-previous-photo").addEventListener("click", () => showGalleryPhoto(gallery.selected - 1, false));
  el("gallery-next-photo").addEventListener("click", () => showGalleryPhoto(gallery.selected + 1, false));
  el("gallery-photo").addEventListener("load", galleryPhotoLoaded);
  el("gallery-photo").addEventListener("error", galleryPhotoFailed);

  return {
    gallery, galleryItems, openGallery, finishGalleryClose, loadGalleryPage, nextGalleryPage,
    previousGalleryPage, showGalleryPhoto, showGalleryGrid, galleryPhotoLoaded, galleryPhotoFailed, galleryKeydown,
  };
}
