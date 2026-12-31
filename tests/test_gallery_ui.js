"use strict";

const assert = require("node:assert/strict");
const test = require("node:test");

let createGallery;
test.before(async () => {
  ({ createGallery } = await import("../web/gallery.js"));
});

function item(index = 0) {
  const filename = `photo-${String(index).padStart(2, "0")}.jpg`;
  return { filename, camera_id: "downtown-live", camera_name: `Camera ${index}`,
    captured_at: "2026-12-05T04:30:00Z", url: `/api/snapshots/${filename}`,
    thumbnail_url: `/api/snapshots/${filename}/thumbnail`, view_url: `/api/snapshots/${filename}/view` };
}

const response = payload => ({ ok: true, json: async () => payload });
const tick = () => new Promise(resolve => setImmediate(resolve));

function harness(fetcher = async () => response({ items: [], next_cursor: null })) {
  const requests = [], imageRequests = [], created = [], timers = new Map(), nodes = new Map();
  let timer = 0;
  const document = { activeElement: null };
  function makeNode(tag = "div") {
    const node = { tagName: tag.toUpperCase(), children: [], dataset: {}, attributes: {}, listeners: {},
      hidden: false, disabled: false, isConnected: true, textContent: "",
      setAttribute(name, value) { this.attributes[name] = String(value); },
      removeAttribute(name) { delete this[name]; delete this.attributes[name]; },
      addEventListener(name, callback) { (this.listeners[name] ||= []).push(callback); },
      append(...children) { this.children.push(...children); },
      replaceChildren(...children) { this.children = children; },
      querySelectorAll(selector) {
        const found = [];
        const visit = parent => parent.children.forEach(child => {
          if (child.tagName.toLowerCase() === selector) found.push(child);
          visit(child);
        });
        visit(this);
        return found;
      },
      querySelector(selector) { return this.querySelectorAll(selector)[0] || null; },
      focus() { document.activeElement = this; } };
    if (tag === "img") Object.defineProperty(node, "src", { configurable: true,
      get() { return this.url; }, set(value) { this.url = value; imageRequests.push(value); } });
    created.push(node);
    return node;
  }
  const el = id => {
    if (!nodes.has(id)) { const node = makeNode(id === "gallery-photo" ? "img" : "div"); node.id = id; nodes.set(id, node); }
    return nodes.get(id);
  };
  const dialog = el("snapshot-gallery");
  dialog.open = false;
  dialog.showModal = () => { dialog.open = true; };
  document.activeElement = el("open-gallery");
  document.createElement = makeNode;
  const context = createGallery({ document, el,
    location: { href: "http://kiosk.test:8765/", origin: "http://kiosk.test:8765" },
    setTimeout: (callback, delay) => { timers.set(++timer, { callback, delay }); return timer; },
    clearTimeout: id => timers.delete(id),
    fetch: async (url, options) => { requests.push({ url, ...options }); return fetcher(url, options); } });
  const { gallery } = context;
  return { context, gallery, document, el, dialog, requests, imageRequests, created, timers };
}

test("the gallery makes no requests until opened and empty archives stay compact", async () => {
  const h = harness();
  await h.context.loadGalleryPage(0);
  assert.equal(h.requests.length, 0);
  h.context.openGallery();
  assert.equal(h.requests.length, 1);
  assert.equal(h.requests[0].url, "/api/snapshots");
  assert.equal(h.requests[0].cache, "no-store");
  assert.equal(h.el("gallery-status").textContent, "Loading saved photos…");
  await tick();
  assert.match(h.el("gallery-status").textContent, /^No saved photos yet/);
  assert.equal(h.el("gallery-pagination").hidden, true);
  assert.equal(h.imageRequests.length, 0);
  assert.equal(h.el("open-gallery").attributes["aria-expanded"], "true");
});

test("a page preserves newest-first order and loads only lazy thumbnail images", async () => {
  const items = Array.from({ length: 15 }, (_, index) => item(20 - index));
  const h = harness(async () => response({ items, next_cursor: "photo-09.jpg" }));
  h.context.openGallery(); await tick();
  const buttons = h.el("gallery-grid").children;
  assert.equal(buttons.length, 12);
  assert.deepEqual(buttons.map(button => button.dataset.filename), items.slice(0, 12).map(photo => photo.filename));
  assert.equal(h.imageRequests.length, 12);
  assert.ok(h.imageRequests.every(url => url.endsWith("/thumbnail")));
  for (const image of h.created.filter(node => node.tagName === "IMG" && node !== h.el("gallery-photo"))) {
    assert.equal(image.loading, "lazy");
    assert.equal(image.decoding, "async");
  }
  assert.equal(h.el("gallery-status").textContent, "12 saved photos");
  assert.equal(h.el("gallery-pagination").hidden, false);
  assert.equal(h.el("gallery-previous-page").disabled, true);
  assert.equal(h.el("gallery-next-page").disabled, false);
});

test("cursor paging replaces the grid and previous returns to the newest page", async () => {
  const first = Array.from({ length: 12 }, (_, index) => item(index));
  const h = harness(async url => response(url.includes("before=")
    ? { items: [item(12), item(13), item(14)], next_cursor: null }
    : { items: first, next_cursor: "photo-11.jpg" }));
  h.context.openGallery(); await tick();
  h.context.nextGalleryPage(); await tick();
  assert.equal(h.requests[1].url, "/api/snapshots?before=photo-11.jpg");
  assert.equal(h.el("gallery-grid").children.length, 3);
  assert.equal(h.el("gallery-page-label").textContent, "Page 2");
  assert.equal(h.el("gallery-next-page").disabled, true);
  assert.equal(h.el("gallery-previous-page").disabled, false);
  h.context.previousGalleryPage(); await tick();
  assert.equal(h.requests[2].url, "/api/snapshots");
  assert.equal(h.el("gallery-grid").children.length, 12);
  assert.equal(h.gallery.page, 0);
});

test("one selected original has camera/time labels, keyboard navigation, and Download", async () => {
  const h = harness(async () => response({ items: [item(1), item(2), item(3)], next_cursor: null }));
  h.context.openGallery(); await tick();
  h.el("gallery-grid").children[1].listeners.click[0]();
  assert.equal(h.gallery.selected, 1);
  assert.equal(h.el("gallery-detail").hidden, false);
  assert.equal(h.el("gallery-browser").hidden, true);
  assert.equal(h.el("gallery-photo").src, "http://kiosk.test:8765/api/snapshots/photo-02.jpg/view");
  assert.equal(h.el("gallery-download").href, "http://kiosk.test:8765/api/snapshots/photo-02.jpg");
  assert.equal(h.el("gallery-download").download, "photo-02.jpg");
  assert.equal(h.el("gallery-photo-title").textContent, "Camera 2");
  assert.match(h.el("gallery-photo-time").textContent, /Dec 4, 2026/);
  assert.match(h.el("gallery-photo-time").textContent, /8:30:00 PM PST/);
  assert.equal(h.document.activeElement, h.el("gallery-back"));
  h.context.galleryPhotoLoaded();
  assert.equal(h.el("gallery-photo").hidden, false);
  assert.equal(h.el("gallery-photo-status").hidden, true);
  let prevented = 0;
  h.context.galleryKeydown({ key: "ArrowRight", preventDefault() { prevented++; } });
  assert.equal(h.gallery.selected, 2);
  assert.equal(h.el("gallery-next-photo").disabled, true);
  assert.equal(prevented, 1);
  h.context.galleryKeydown({ key: "ArrowRight", preventDefault() {} });
  assert.equal(h.gallery.selected, 2, "arrow navigation cannot escape the bounded page");
  assert.equal(h.created.filter(node => node.id === "gallery-photo").length, 1);
  assert.ok(!h.created.some(node => node.tagName === "VIDEO"));
});

test("returning to the grid releases the full photo and restores its button focus", async () => {
  const h = harness(async () => response({ items: [item(0)], next_cursor: null }));
  h.context.openGallery(); await tick();
  const button = h.el("gallery-grid").children[0];
  h.context.showGalleryPhoto(0);
  h.context.showGalleryGrid();
  assert.equal(h.el("gallery-photo").src, undefined);
  assert.equal(h.el("gallery-photo").hidden, true);
  assert.equal(h.el("gallery-detail").hidden, true);
  assert.equal(h.el("gallery-pagination").hidden, true, "a single page stays compact after returning");
  assert.equal(h.document.activeElement, button);
});

test("closing aborts requests, releases images, and restores opener focus", async () => {
  let resolve;
  const h = harness(() => new Promise(done => { resolve = done; }));
  h.context.openGallery();
  const signal = h.requests[0].signal;
  h.dialog.open = false;
  h.context.finishGalleryClose();
  assert.equal(signal.aborted, true);
  assert.equal(h.el("gallery-grid").children.length, 0);
  assert.equal(h.el("gallery-photo").src, undefined);
  assert.equal(h.gallery.items.length, 0);
  assert.equal(h.document.activeElement, h.el("open-gallery"));
  assert.equal(h.el("open-gallery").attributes["aria-expanded"], "false");
  resolve(response({ items: [item(8)], next_cursor: null }));
  await tick();
  assert.equal(h.gallery.items.length, 0, "a response arriving after close is ignored");
});

test("reopening reloads newest photos and ignores the previous open's late response", async () => {
  const resolvers = [];
  const h = harness(() => new Promise(done => resolvers.push(done)));
  h.context.openGallery();
  h.dialog.open = false; h.context.finishGalleryClose();
  h.context.openGallery();
  resolvers[1](response({ items: [item(20)], next_cursor: null })); await tick();
  resolvers[0](response({ items: [item(1)], next_cursor: null })); await tick();
  assert.equal(h.requests.length, 2);
  assert.ok(h.requests.every(request => request.url === "/api/snapshots"));
  assert.equal(h.gallery.items[0].filename, "photo-20.jpg");
});

test("load failures show Retry and a retry can recover without closing", async () => {
  let count = 0;
  const h = harness(async () => ++count === 1
    ? { ok: false, json: async () => ({ error: "Saved photos are temporarily unavailable" }) }
    : response({ items: [item(0)], next_cursor: null }));
  h.context.openGallery(); await tick();
  assert.equal(h.el("gallery-status").dataset.state, "error");
  assert.match(h.el("gallery-status").textContent, /temporarily unavailable/);
  assert.equal(h.el("gallery-retry").hidden, false);
  await h.context.loadGalleryPage(0, true);
  assert.equal(h.el("gallery-retry").hidden, true);
  assert.equal(h.el("gallery-grid").children.length, 1);
});

test("listing requests time out without background retries", async () => {
  const h = harness((url, options) => new Promise((resolve, reject) => options.signal.addEventListener("abort", () => {
    const error = new Error("Aborted"); error.name = "AbortError"; reject(error);
  })));
  h.context.openGallery();
  const timer = [...h.timers.values()][0];
  assert.equal(timer.delay, 15000);
  timer.callback(); await tick();
  assert.match(h.el("gallery-status").textContent, /timed out/);
  assert.equal(h.requests.length, 1);
  assert.equal(h.gallery.busy, false);
});

test("gallery image and download URLs must remain on the kiosk origin", () => {
  const h = harness();
  for (const key of ["url", "thumbnail_url", "view_url"]) {
    assert.throws(() => h.context.galleryItems([{ ...item(), [key]: "https://elsewhere.test/photo.jpg" }]), /invalid link/);
  }
  assert.throws(() => h.context.galleryItems([{ ...item(), url: "javascript:alert(1)" }]), /invalid link/);
});

test("failed thumbnail and full-image loads keep useful labels and download access", async () => {
  const h = harness(async () => response({ items: [item()], next_cursor: null }));
  h.context.openGallery(); await tick();
  const thumbnail = h.el("gallery-grid").children[0].children[0];
  thumbnail.children[0].listeners.error[0]();
  assert.equal(thumbnail.children[0].hidden, true);
  assert.equal(thumbnail.children[1].hidden, false);
  h.context.showGalleryPhoto(0);
  h.context.galleryPhotoFailed();
  assert.equal(h.el("gallery-photo").hidden, true);
  assert.match(h.el("gallery-photo-status").textContent, /try Download/);
  assert.equal(h.el("gallery-photo-title").textContent, "Camera 0");
  assert.ok(h.el("gallery-download").href.endsWith("/photo-00.jpg"));
});
