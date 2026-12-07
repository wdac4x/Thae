const CACHE_NAME = "mochi-for-her-v1";
const CORE_ASSETS = [
  "./",
  "./index.html",
  "./manifest.webmanifest",
  "./service-worker.js",
  "./pwa-register.js",
  "./icons/mochi-180.png",
  "./icons/mochi-192.png",
  "./icons/mochi-512.png"
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then((cache) => cache.addAll(CORE_ASSETS))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys.filter((key) => key.startsWith("mochi-for-her-") && key !== CACHE_NAME)
          .map((key) => caches.delete(key))
      ))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET") return;

  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;

  if (request.mode === "navigate") {
    const cacheUrl = new URL(url);
    cacheUrl.search = "";
    if (cacheUrl.pathname.endsWith("/")) cacheUrl.pathname += "index.html";

    event.respondWith(
      fetch(request).then(async (response) => {
        if (response.ok) {
          await (await caches.open(CACHE_NAME)).put(cacheUrl.href, response.clone());
        }
        return response;
      }).catch(async () => {
        const cache = await caches.open(CACHE_NAME);
        const fallbackUrl = new URL("./index.html", self.registration.scope);
        return (await cache.match(cacheUrl.href)) || (await cache.match(fallbackUrl.href));
      })
    );
    return;
  }

  event.respondWith(
    caches.open(CACHE_NAME).then(async (cache) => {
      const cached = await cache.match(request);
      if (cached) return cached;
      return fetch(request).then(async (response) => {
        if (response.ok) {
          await cache.put(request, response.clone());
        }
        return response;
      });
    })
  );
});
