/* Python Backend Quest: offline support.
   The page is network-first (a new deploy shows up on the next open), with the cached copy as the
   offline fallback; icons and the manifest are cache-first; Google Fonts are stale-while-revalidate. */
const VERSION = 'pbq-shell-v8-roadmap';
const FONTS = 'pbq-fonts-v1';
const PYODIDE = 'pbq-pyodide-0.26.4';
const PYODIDE_PREFIX = 'https://cdn.jsdelivr.net/pyodide/v0.26.4/full/';
const SHELL = [
  './',
  'manifest.webmanifest',
  'icons/icon.svg',
  'icons/favicon-32.png',
  'icons/icon-192.png',
  'icons/icon-512.png',
  'icons/maskable-512.png',
  'icons/apple-touch-icon.png'
];
// Study material (lesson notes, quizzes, tasks): small, so it is cached up front for offline study.
// build.py checks that this list matches the published content files.
const CONTENT = Array.from({length:44}, (_,i) => `content/w${String(i+1).padStart(2,'0')}.json`);
// Python roadmap topics. roadmap/python.full.json (the owner's local copy of roadmap.sh texts) is not listed on purpose:
// it does not exist on the public site, and one missing file would fail the whole precache. It is cached when fetched.
const ROADMAP = ['roadmap/python.json'];
const PAGE_TIMEOUT_MS = 4000;
// Same stylesheet URL as the page's <link>; build.py checks that they match.
const FONT_CSS = 'https://fonts.googleapis.com/css2?family=Golos+Text:wght@400..800&family=JetBrains+Mono:wght@500;600;700&family=Unbounded:wght@500..800&display=swap';
const FONT_SUBSETS = ['cyrillic', 'latin', 'latin-ext'];

self.addEventListener('install', event => {
  event.waitUntil(Promise.all([
    caches.open(VERSION).then(cache => cache.addAll(SHELL).then(() => cache.addAll([...CONTENT, ...ROADMAP]).catch(() => {}))),
    warmFonts().catch(() => {})  // fonts are a nicety: never fail the install over them
  ]).then(() => self.skipWaiting()));
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(k => k !== VERSION && k !== FONTS && k !== PYODIDE).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', event => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin === self.location.origin) {
    const isPage = req.mode === 'navigate' || url.pathname.endsWith('/') || url.pathname.endsWith('/index.html');
    // study material changes with deploys: fresh from the network, cached copy when offline
    const isContent = url.pathname.includes('/content/') || url.pathname.includes('/roadmap/');
    event.respondWith(isPage ? pageFirst(event) : isContent ? networkFirst(event) : cacheFirst(req));
  } else if (url.hostname === 'fonts.googleapis.com' || url.hostname === 'fonts.gstatic.com') {
    event.respondWith(fontsSWR(event));
  } else if (req.url.startsWith(PYODIDE_PREFIX)) {
    // Python for the task checker: ~12 MB, versioned URL, so it never changes once cached
    event.respondWith(caches.open(PYODIDE).then(async cache => {
      const hit = await cache.match(req, { ignoreVary: true });
      if (hit) return hit;
      const res = await fetch(req);
      if (res.ok) cache.put(req, res.clone());
      return res;
    }));
  }
});

async function pageFirst(event) {
  const cache = await caches.open(VERSION);
  const network = fetch(event.request).then(res => {
    if (res.ok) cache.put('./', res.clone());
    return res;
  });
  event.waitUntil(network.catch(() => {}));
  const timeout = new Promise(resolve => setTimeout(resolve, PAGE_TIMEOUT_MS));
  try {
    const res = await Promise.race([network, timeout]);
    if (res) return res;
  } catch (e) { /* offline: fall back to the cached page */ }
  const cached = await cache.match('./');
  return cached || network;
}

async function networkFirst(event) {
  const cache = await caches.open(VERSION);
  try {
    const res = await fetch(event.request);
    if (res.ok) cache.put(event.request, res.clone());
    return res;
  } catch (e) {
    const hit = await cache.match(event.request, { ignoreSearch: true });
    if (hit) return hit;
    throw e;
  }
}

async function cacheFirst(req) {
  const cache = await caches.open(VERSION);
  const hit = await cache.match(req, { ignoreSearch: true });
  if (hit) return hit;
  const res = await fetch(req);
  if (res.ok) cache.put(req, res.clone());
  return res;
}

// Cache the stylesheet and the Russian/Latin font files right away, so the very first offline launch keeps the fonts.
async function warmFonts() {
  const cache = await caches.open(FONTS);
  const res = await fetch(FONT_CSS, { mode: 'cors', credentials: 'omit' });
  if (!res.ok) return;
  const css = await res.clone().text();
  await cache.put(FONT_CSS, res);
  const urls = new Set();
  for (const m of css.matchAll(/\/\* ([a-z-]+) \*\/\s*@font-face\s*{[^}]*?url\(([^)]+)\)/g)) {
    if (FONT_SUBSETS.includes(m[1])) urls.add(m[2]);
  }
  await Promise.all([...urls].map(u => fetch(u, { mode: 'cors', credentials: 'omit' }).then(r => r.ok && cache.put(u, r))));
}

async function fontsSWR(event) {
  const cache = await caches.open(FONTS);
  const hit = await cache.match(event.request, { ignoreVary: true });
  const network = fetch(event.request).then(res => {
    if (res.ok || res.type === 'opaque') cache.put(event.request, res.clone());
    return res;
  });
  if (hit) {
    event.waitUntil(network.catch(() => {}));
    return hit;
  }
  return network;
}
