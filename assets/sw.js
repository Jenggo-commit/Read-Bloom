self.addEventListener('install', event => event.waitUntil(caches.open('read-bloom-v1').then(cache => cache.addAll(['/','/assets/index.html','/assets/styles.css','/assets/app.js','/assets/manifest.webmanifest']))));
self.addEventListener('fetch', event => event.respondWith(caches.match(event.request).then(cached => cached || fetch(event.request))));
