/* Stat uz: parol bilan ochilgan ilova fayllarini telefonning oʻzidan beradi (internetsiz ham ishlaydi) */
const ROOT = new URL('./', self.location).href, APP = 'su-app', KEY = ROOT + '__app/';
self.addEventListener('install', e => e.waitUntil(self.skipWaiting()));
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));

async function app(rel) {
  const c = await caches.open(APP);
  if (!(await c.match(KEY + 'index.html'))) return null;          /* hali parol kiritilmagan */
  return c.match(KEY + rel);
}
async function page(req, rel) {
  if (rel === '' || rel === 'index.html') {
    if (new URL(req.url).searchParams.has('lock')) return fetch(req);
    return (await app('index.html')) || fetch(req);
  }
  return (await app(decodeURIComponent(rel))) || fetch(req);
}
/* SIAT: avval toʻgʻridan-toʻgʻri, boʻlmasa saytdagi kunlik nusxa */
let direct = true;
async function net(u) {
  const m = /^https:\/\/(?:api\.)?siat\.stat\.uz\/.*sdmx_data_(\d+)\.json/.exec(u);
  if (!/^https:\/\//.test(u)) return new Response('', { status: 400 });
  if (direct || !m) {
    try { const r = await fetch(u, { mode: 'cors', credentials: 'omit', cache: 'no-store' }); if (r.ok) return r } catch (e) { if (m) direct = false }
  }
  if (m) try { const r = await fetch(ROOT + 'siat/' + m[1] + '.json', { cache: 'no-cache' }); if (r.ok) return r } catch (e) { }
  return new Response('', { status: 502 });
}
self.addEventListener('fetch', e => {
  const q = e.request; if (q.method !== 'GET') return;
  const u = new URL(q.url);
  if (u.origin === location.origin && u.pathname === '/net') return e.respondWith(net(u.searchParams.get('u') || ''));
  if (u.hostname === 'api.siat.stat.uz' || (u.hostname === 'siat.stat.uz' && u.pathname.includes('sdmx_data_'))) return e.respondWith(net(q.url));
  if (!q.url.startsWith(ROOT)) return;
  const rel = q.url.slice(ROOT.length).split(/[?#]/)[0];
  if (/^(sw\.js|ver\.json|data\.bin|icon\.png|robots\.txt|siat\/|news\/)/.test(rel)) return;
  /* Usturlob ovozi: bir marta yuklangani telefonda qoladi (fayllar shifrlangan) */
  if (/^voice\/[0-9a-f]{40}\.bin$/.test(rel)) return e.respondWith(caches.open('su-voice').then(c => c.match(q.url).then(h => h || fetch(q.url).then(r => { if (r.ok) c.put(q.url, r.clone()); return r }))));
  e.respondWith(page(q, rel));
});
