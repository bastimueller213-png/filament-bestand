// Offline-Cache für Filament-Bestand. Der Bestand selbst liegt im privaten Repo und im Speicher des Geräts, nicht hier.
// Bei jeder neuen Version CACHE_VERSION hochzählen, sonst bekommen Handy und Laptop die Änderung nicht.
const CACHE_VERSION = 'filament-v1.0.0';
const FILES = [
  './',
  './index.html',
  './manifest.webmanifest',
  './icons/icon-192.png',
  './icons/icon-512.png',
  './icons/icon-maskable-512.png',
  './icons/apple-touch-icon.png'
];

self.addEventListener('install', event => {
  event.waitUntil(caches.open(CACHE_VERSION).then(cache => cache.addAll(FILES)));
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(k => k !== CACHE_VERSION).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

// Die Seite bittet den wartenden Worker zu übernehmen, wenn man auf „Aktualisieren“ tippt.
self.addEventListener('message', event => {
  if (event.data === 'skipWaiting') self.skipWaiting();
});

// Cache zuerst: Die App startet sofort, auch ohne Netz in der Werkstatt.
// Anfragen an GitHub (api.github.com) laufen immer direkt ins Netz und werden nie gespeichert.
self.addEventListener('fetch', event => {
  const req = event.request;
  if (req.method !== 'GET' || new URL(req.url).origin !== self.location.origin) return;
  event.respondWith(
    caches.match(req, { ignoreSearch: true }).then(hit => {
      if (hit) return hit;
      return fetch(req).catch(() => (req.mode === 'navigate' ? caches.match('./index.html') : Response.error()));
    })
  );
});
