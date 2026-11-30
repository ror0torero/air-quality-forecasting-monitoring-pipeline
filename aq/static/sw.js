"use strict";

const cacheName = "aq-replay-shell-v1";
const shell = new Set(["/", "/styles.css", "/app.js"]);

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(cacheName).then((cache) => cache.addAll(Array.from(shell))).then(() => self.skipWaiting()));
});
self.addEventListener("activate", (event) => {
  event.waitUntil(caches.keys().then((keys) => Promise.all(keys
    .filter((key) => key.startsWith("aq-replay-shell-") && key !== cacheName)
    .map((key) => caches.delete(key)))).then(() => self.clients.claim()));
});
self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  if (event.request.method !== "GET" || url.origin !== self.location.origin || !shell.has(url.pathname)) return;
  event.respondWith(fetch(event.request).then((response) => {
    if (!response.ok) throw new Error("App shell unavailable");
    return response;
  }).catch(() => caches.match(url.pathname)));
});
