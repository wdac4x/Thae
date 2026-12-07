const CACHE_NAME = "mochi-tree-shell-v1";
const CORE_ASSETS = [
  "./",
  "./index.html",
  "./her.html",
  "./friends.html",
  "./tree3d.html",
  "./three.min.js",
  "./og.png",
  "./manifest.webmanifest",
  "./pwa-register.js",
  "./icons/mochi-180.png",
  "./icons/mochi-192.png",
  "./icons/mochi-512.png",
  "./LICENSE-three.txt"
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
        keys.filter((key) => key.startsWith("mochi-tree-") && key !== CACHE_NAME)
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
        return (await cache.match(cacheUrl.href)) || (await cache.match("./index.html"));
      })
    );
    return;
  }

  event.respondWith(
    caches.match(request).then((cached) => {
      if (cached) return cached;
      return fetch(request).then(async (response) => {
        if (response.ok) {
          await (await caches.open(CACHE_NAME)).put(request, response.clone());
        }
        return response;
      });
    })
  );
});
