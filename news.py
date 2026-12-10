"""stat.uz «Qoʻmita yangiliklari» nusxasi: news/<til>.json (oxirgi 12 ta yangilik: sarlavha, sana, rasm, qisqa matn).
Roʻyxat sahifadan olinadi, sana va rasm har bir yangilikning oʻz sahifasidan (bir marta, keyin eslab qolinadi).
Ochilmasa eski nusxa qoladi."""
import html, json, os, re, sys, time, urllib.request
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
DIAG = os.environ.get('NEWS_DIAG') == '1'
SEC = {'uz': '/uz/matbuot-markazi/qo-mita-yangiliklar', 'en': '/en/press-center/news-of-committee'}
UA = {'User-Agent': 'Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Mobile Safari/537.36', 'Accept-Language': 'uz,ru;q=0.8,en;q=0.6'}
N = 12

def get(u):
    err = ''
    for t in range(2):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40) as r:
                return r.status, r.read(8 << 20).decode('utf-8', 'replace')
        except Exception as e:
            err = f'{type(e).__name__}: {e}'; time.sleep(2)
    return 0, err

def clean(s): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s or ''))).strip()
def absu(u): return '' if not u else u if u.startswith('http') else 'https://stat.uz' + (u if u.startswith('/') else '/' + u)
def meta(x, *names):
    for n in names:
        m = re.search(r'<meta[^>]+(?:property|name|itemprop)="' + re.escape(n) + r'"[^>]+content="([^"]*)"', x) or re.search(r'<meta[^>]+content="([^"]*)"[^>]+(?:property|name|itemprop)="' + re.escape(n) + r'"', x)
        if m and m.group(1).strip(): return html.unescape(m.group(1)).strip()
    return ''

def listing(x, sec):
    out, seen = [], set()
    for m in re.finditer(r'<a[^>]+href="(?:https://stat\.uz)?(' + re.escape(sec) + r'/(\d+)-[^"#?]*)"[^>]*>(.*?)</a>', x, re.S):
        u, i, t = m.group(1), m.group(2), clean(m.group(3))
        if i in seen or len(t) < 12: continue
        seen.add(i); out.append({'id': i, 't': t, 'u': absu(u)})
    return out

def detail(u):
    s, x = get(u)
    if s != 200: return {}
    if DIAG and not detail.saved: detail.saved = True; open(os.path.join(OUT, '_sample_article.html'), 'w', encoding='utf-8').write(x)
    d = meta(x, 'article:published_time', 'datePublished', 'dateCreated')
    if not d:
        m = re.search(r'<time[^>]+datetime="([^"]+)"', x) or re.search(r'(\d{2}\.\d{2}\.\d{4})', x[x.find('<body'):] if '<body' in x else x)
        d = m.group(1) if m else ''
    m = re.match(r'(\d{4})-(\d{2})-(\d{2})', d) or re.match(r'(\d{2})\.(\d{2})\.(\d{4})', d)
    if m: d = '-'.join(m.groups()) if len(m.group(1)) == 4 else f'{m.group(3)}-{m.group(2)}-{m.group(1)}'
    img = meta(x, 'og:image', 'twitter:image', 'image')
    if not img:
        b = x[x.find('<body'):] if '<body' in x else x
        m = re.search(r'<img[^>]+src="([^"]+/images/[^"]+\.(?:jpe?g|png|webp))"', b, re.I)
        img = m.group(1) if m else ''
    desc = meta(x, 'og:description', 'description')
    if DIAG and not detail.shown:
        detail.shown = True
        print('MAQOLA', u, '\n  sana:', d, '\n  rasm:', img, '\n  matn:', desc[:160])
        for k in re.findall(r'<meta[^>]+>', x)[:40]: print('  ', k[:200])
        for m in re.finditer(r'\d{2}\.\d{2}\.\d{4}', x): print('  sana atrofi:', clean(x[max(0, m.start() - 200):m.end() + 60])[:200]); break
    return {'d': d if re.match(r'\d{4}-\d{2}-\d{2}$', d) else '', 'img': absu(img), 'x': clean(desc)[:300]}
detail.shown = False; detail.saved = False

def alt(x, lang):
    m = re.search(r'<link[^>]+href="([^"]+)"[^>]+hreflang="' + lang, x) or re.search(r'<link[^>]+hreflang="' + lang + r'[^"]*"[^>]+href="([^"]+)"', x)
    return re.sub(r'^https://stat\.uz', '', m.group(1)).rstrip('/') if m else ''

pages = {}
for lg in ('uz', 'en', 'ru'):
    sec = SEC.get(lg) or alt(pages.get('uz', ''), 'ru') or alt(pages.get('en', ''), 'ru')
    if not sec: print(f'{lg}: boʻlim topilmadi'); continue
    s, x = get('https://stat.uz' + sec)
    if DIAG: print(f'--- {lg} {sec} {s} {len(x)}')
    if s != 200: print(f'{lg}: sahifa ochilmadi ({x[:80]}), eski nusxa qoladi'); continue
    pages[lg] = x
    if DIAG: open(os.path.join(OUT, f'_sample_list_{lg}.html'), 'w', encoding='utf-8').write(x)
    items = listing(x, sec)[:N]
    if not items: print(f'{lg}: roʻyxat topilmadi, eski nusxa qoladi'); continue
    p = os.path.join(OUT, lg + '.json')
    try: old = {o['id']: o for o in json.load(open(p, encoding='utf-8')).get('items', []) if o.get('id')}
    except Exception: old = {}
    for it in items:
        o = old.get(it['id'])
        it.update({k: o.get(k, '') for k in ('d', 'img', 'x')} if o and (o.get('d') or o.get('img')) else detail(it['u']))
    json.dump({'at': int(time.time()), 'src': 'https://stat.uz' + sec, 'items': items}, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'{lg}: {len(items)} ta yangilik, sanasi bor {sum(1 for i in items if i["d"])}, rasmi bor {sum(1 for i in items if i["img"])}')
