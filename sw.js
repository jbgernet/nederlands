// Cache pour l'usage hors connexion. Changer VERSION à chaque mise à jour du module.
const VERSION = 'v13';
const CACHE = 'neerlandais-' + VERSION;
// Les enregistrements audio ne changent jamais (leur nom vient du texte) : cache à part, gardé entre les versions.
const AUDIO = 'neerlandais-audio';
const FILES = ['./', 'index.html', 'audio/list.js', 'manifest.webmanifest', 'icons/icon-192.png', 'icons/icon-512.png', 'icons/apple-touch-icon.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== CACHE && k !== AUDIO).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
// Réseau d'abord (pour avoir les nouvelles leçons), cache si hors connexion.
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  if (/\/audio\/[0-9a-f]{8}\.mp3$/.test(new URL(e.request.url).pathname)) {
    e.respondWith(caches.open(AUDIO).then(c => c.match(e.request).then(hit => hit || fetch(e.request).then(r => {
      if (r.ok) c.put(e.request, r.clone());
      return r;
    }))));
    return;
  }
  e.respondWith(
    fetch(e.request).then(r => {
      if (r.ok || r.type === 'opaque') { const copy = r.clone(); caches.open(CACHE).then(c => c.put(e.request, copy)); }
      return r;
    }).catch(() => caches.match(e.request, { ignoreSearch: true }))
  );
});
