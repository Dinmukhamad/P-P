/* Python Backend Quest: offline support.
   The page is network-first (a new deploy shows up on the next open), with the cached copy as the
   offline fallback; icons and the manifest are cache-first; Google Fonts are stale-while-revalidate. */
const VERSION = 'pbq-shell-v1';
const FONTS = 'pbq-fonts-v1';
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
const PAGE_TIMEOUT_MS = 4000;
// Same stylesheet URL as the page's <link>; build.py checks that they match.
const FONT_CSS = 'https://fonts.googleapis.com/css2?family=Golos+Text:wght@400..800&family=JetBrains+Mono:wght@500;600;700&family=Unbounded:wght@500..800&display=swap';
const FONT_SUBSETS = ['cyrillic', 'latin', 'latin-ext'];

self.addEventListener('install', event => {
  event.waitUntil(Promise.all([
    caches.open(VERSION).then(cache => cache.addAll(SHELL)),
    warmFonts().catch(() => {})  // fonts are a nicety: never fail the install over them
  ]).then(() => self.skipWaiting()));
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(k => k !== VERSION && k !== FONTS).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', event => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin === self.location.origin) {
    const isPage = req.mode === 'navigate' || url.pathname.endsWith('/') || url.pathname.endsWith('/index.html');
    event.respondWith(isPage ? pageFirst(event) : cacheFirst(req));
  } else if (url.hostname === 'fonts.googleapis.com' || url.hostname === 'fonts.gstatic.com') {
    event.respondWith(fontsSWR(event));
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
