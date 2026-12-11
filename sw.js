/* P4(기획서 P-11): 인터넷 없이 여는 웹.
   index.html은 네트워크 먼저(안 되면 캐시) — 인터넷이 있으면 언제나 새 버전.
   글꼴과 그림, 그 밖의 같은 출처 파일은 캐시 먼저 — 늦게 부르는 그림도 처음 받은 뒤부터 캐시에 든다.
   캐시 이름에 BUILD 번호(등록 주소의 ?v=)를 넣어, 새 버전이 오면 예전 캐시를 지운다. */
const V = new URL(self.location).searchParams.get('v') || '0';
const CACHE = 'throne-swap-' + V;
const CORE = ['./', 'index.html', 'manifest.webmanifest', 'manifest.en.webmanifest', 'favicon.ico', 'fonts/galmuri.css',
  'fonts/Galmuri7.woff2', 'fonts/Galmuri9.woff2', 'fonts/Galmuri11.woff2', 'fonts/Galmuri11-Bold.woff2', 'fonts/Galmuri14.woff2',
  'art/manifest.json'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => Promise.all(CORE.map(u => c.add(u).catch(() => null)))).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith('throne-swap-') && k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', e => {
  const r = e.request;
  if (r.method !== 'GET') return;
  const u = new URL(r.url);
  if (u.origin !== self.location.origin) return;
  const isPage = r.mode === 'navigate' || /\/(index\.html)?$/.test(u.pathname);
  if (isPage) {
    e.respondWith(fetch(r).then(res => { const cp = res.clone(); caches.open(CACHE).then(c => c.put(r, cp)); return res; })
      .catch(() => caches.match(r, { ignoreSearch: true }).then(m => m || caches.match('index.html'))));
    return;
  }
  e.respondWith(caches.match(r).then(m => m || fetch(r).then(res => {
    if (res.ok) { const cp = res.clone(); caches.open(CACHE).then(c => c.put(r, cp)); }
    return res;
  })));
});
