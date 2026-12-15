// Offline support for Paisa when it is installed from its own web address.
// The page comes from the network when it answers within 4 seconds, so updates arrive on their own;
// otherwise the copy saved on the phone opens. Change VERSION only when the list of app files changes.
const VERSION = 'paisa-v1';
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
  if (req.mode === 'navigate') {
    e.respondWith(fresh(req, 4000).catch(() => caches.match('index.html').then(r => r || caches.match('./'))));
    return;
  }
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

// The newest page from the network, saved for offline use. Too slow or failing: rejects, and the saved copy is used.
function fresh(req, ms) {
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error('slow network')), ms);
    fetch(req).then(r => {
      clearTimeout(timer);
      if (!r.ok) { reject(new Error('HTTP ' + r.status)); return; }
      const copy = r.clone();
      caches.open(VERSION).then(c => c.put('index.html', copy));
      resolve(r);
    }, err => { clearTimeout(timer); reject(err); });
  });
}
