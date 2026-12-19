/* VANI · offline cache (critical for low-data rural connections) */
const CACHE = "vani-v2";
const ASSETS = [
    "/",
    "/index.html",
    "/manifest.webmanifest",
    "/css/style.css",
    "/css/fonts.css",
    "/js/api.js",
    "/js/ui.js",
    "/js/views.js",
    "/js/app.js",
    "/assets/icon-512.svg",
    "/assets/logo.svg",
];

self.addEventListener("install", (e) => {
    e.waitUntil(caches.open(CACHE).then((c) => c.addAll(ASSETS)));
    self.skipWaiting();
});

self.addEventListener("activate", (e) => {
    e.waitUntil(
        caches.keys().then((keys) =>
            Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))
        )
    );
    self.clients.claim();
});

self.addEventListener("fetch", (e) => {
    if (e.request.method !== "GET") return;
    e.respondWith(caches.match(e.request).then((hit) => hit || fetch(e.request)));
});