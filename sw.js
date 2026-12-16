// Offline support and instant opening for Paisa when it is installed from its own web address.
// The app opens straight from the copy saved on the phone, so a slow network never delays it.
// The newest version is fetched in the background; when it differs, the page is told, and it is used from the next open.
// Change VERSION only when the list of app files changes.
const VERSION = 'paisa-v2';
const FONTS = 'paisa-fonts';
const SHELL = ['./', 'index.html', 'manifest.webmanifest', 'icons/icon-192.png', 'icons/icon-512.png', 'icons/apple-touch-icon.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k !== VERSION && k !== FONTS).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (req.mode === 'navigate') { e.respondWith(openPage(e)); return; }
  if (url.hostname === 'fonts.googleapis.com' || url.hostname === 'fonts.gstatic.com') {
    e.respondWith(caches.open(FONTS).then(async c => {
      const saved = await c.match(req);
      const net = fetch(req).then(r => { if (r.ok || r.type === 'opaque') c.put(req, r.clone()); return r; }).catch(() => saved || Response.error());
      return saved || net;
    }));
    return;
  }
  if (url.origin === self.location.origin) {
    e.respondWith(caches.match(req).then(saved => saved || fetch(req)));
  }
});

// The saved page at once, if there is one; the network only for the very first open.
async function openPage(e) {
  const cache = await caches.open(VERSION);
  const saved = await cache.match('index.html');
  const refresh = refreshPage(e.request, cache);
  if (saved) { e.waitUntil(refresh); return saved; }
  return (await refresh) || (await cache.match('./')) || Response.error();
}

// Fetch the newest page and save it for next time. Tells open windows when it changed.
async function refreshPage(req, cache) {
  try {
    const r = await fetch(req, { cache: 'no-store' });
    if (!r.ok) return null;
    const now = await r.clone().text();
    const before = await cache.match('index.html');
    const changed = before ? (await before.text()) !== now : false;
    await cache.put('index.html', r.clone());
    if (changed) (await self.clients.matchAll({ type: 'window' })).forEach(c => c.postMessage({ type: 'updated' }));
    return r;
  } catch (err) { return null; }
}
