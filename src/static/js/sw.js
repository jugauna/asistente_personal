/* Service Worker — shell cache; APIs NetworkOnly (patrón Pescio/Serwist). */
const CACHE = "asistente-shell-v8";
const PRECACHE = [
  "/",
  "/login",
  "/manifest.webmanifest",
  "/static/js/htmx.min.js",
  "/static/js/offline.js",
  "/static/icons/icon-192.png",
  "/static/icons/icon-512.png",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE).then((cache) => cache.addAll(PRECACHE)).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  const url = new URL(req.url);

  if (req.method !== "GET") return;

  // APIs y health: solo red
  if (url.pathname.startsWith("/api/") || url.pathname === "/health") {
    event.respondWith(fetch(req));
    return;
  }

  // Mismo origen: network-first, fallback cache
  if (url.origin === self.location.origin) {
    event.respondWith(
      fetch(req)
        .then((res) => {
          const copy = res.clone();
          if (res.ok && (req.mode === "navigate" || url.pathname.startsWith("/static/"))) {
            caches.open(CACHE).then((c) => c.put(req, copy));
          }
          return res;
        })
        .catch(async () => {
          const cached = await caches.match(req);
          if (cached) return cached;
          if (req.mode === "navigate") {
            return (await caches.match("/")) || Response.error();
          }
          return Response.error();
        })
    );
    return;
  }

  // CDN (Tailwind / fonts): cache-first tras primer hit
  event.respondWith(
    caches.match(req).then((cached) => {
      if (cached) return cached;
      return fetch(req)
        .then((res) => {
          if (res.ok) {
            const copy = res.clone();
            caches.open(CACHE).then((c) => c.put(req, copy));
          }
          return res;
        })
        .catch(() => cached || Response.error());
    })
  );
});
