/* 내포픽 서비스 워커
   - 홈 화면에 추가(설치)가 브라우저 기본 '앱 설치'로 한 번에 되도록 등록합니다.
   - 화면은 항상 네트워크를 먼저 보고(최신 유지), 네트워크가 없을 때만 저장해 둔 사본을 씁니다.
     그래서 데이터·글을 고쳐 올리면 캐시를 지우지 않아도 바로 새 화면이 보입니다. */
const CACHE = 'naepo-pick-v1';
const CORE = ['./', './index.html'];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE)
      .then((cache) => cache.addAll(CORE).catch(() => {}))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;
  let url;
  try { url = new URL(req.url); } catch (e) { return; }
  if (url.origin !== self.location.origin) return; // 카카오맵·CDN 등 바깥 주소는 그대로 통과

  event.respondWith(
    fetch(req)
      .then((res) => {
        if (res && res.ok && res.type === 'basic') {
          const copy = res.clone();
          caches.open(CACHE).then((cache) => cache.put(req, copy)).catch(() => {});
        }
        return res;
      })
      .catch(() => caches.match(req).then((hit) => {
        if (hit) return hit;
        if (req.mode === 'navigate') return caches.match('./index.html').then((page) => page || Response.error());
        return Response.error();
      }))
  );
});
