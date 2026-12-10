"""stat.uz «Qoʻmita yangiliklari» nusxasi: news/<til>.json (oxirgi 20 ta yangilik).
Avval RSS, boʻlmasa sahifaning oʻzidan oʻqiladi. Ochilmasa eski nusxa qoladi."""
import html, json, os, re, sys, time, urllib.request
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
DIAG = os.environ.get('NEWS_DIAG') == '1'
SEC = {'uz': 'uz/matbuot-markazi/qo-mita-yangiliklar', 'ru': 'ru/press-sluzhba/novosti-komiteta', 'en': 'en/press-center/news-of-committee'}
UA = {'User-Agent': 'Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Mobile Safari/537.36', 'Accept-Language': 'uz,ru;q=0.8,en;q=0.6'}

def get(u):
    for t in range(2):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40) as r:
                b = r.read(8 << 20); c = r.headers.get('Content-Type', '')
                return r.status, c, b.decode('utf-8', 'replace')
        except Exception as e:
            err = f'{type(e).__name__}: {e}'; time.sleep(2)
    return 0, '', err

def clean(s): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s or ''))).strip()
def absu(u): return u if u.startswith('http') else 'https://stat.uz' + (u if u.startswith('/') else '/' + u)

def rss(x):
    out = []
    for it in re.findall(r'<item>(.*?)</item>', x, re.S):
        g = lambda k: (re.search(rf'<{k}>(.*?)</{k}>', it, re.S) or [None, ''])[1]
        d = re.sub(r'^<!\[CDATA\[|\]\]>$', '', g('description').strip())
        im = re.search(r'<img[^>]+src="([^"]+)"', html.unescape(d)) or re.search(r'<enclosure[^>]+url="([^"]+)"', it)
        out.append({'t': clean(re.sub(r'^<!\[CDATA\[|\]\]>$', '', g('title').strip())), 'u': clean(g('link')), 'd': clean(g('pubDate')),
                    'x': clean(html.unescape(d))[:300], 'img': absu(im.group(1)) if im else ''})
    return out

def page(x, sec):
    out, seen = [], set()
    for m in re.finditer(r'<a[^>]+href="(/' + re.escape(sec) + r'/(\d+)-[^"#?]*)"[^>]*>(.*?)</a>', x, re.S):
        u, i, t = m.group(1), m.group(2), clean(m.group(3))
        if i in seen or len(t) < 12: continue
        seen.add(i); near = x[max(0, m.start() - 1500):m.end() + 1500]
        im = re.search(r'<img[^>]+src="([^"]+\.(?:jpe?g|png|webp)[^"]*)"', near, re.I)
        d = re.search(r'(\d{2}\.\d{2}\.\d{4}(?: \d{2}:\d{2})?)', near)
        out.append({'t': t, 'u': absu(u), 'd': d.group(1) if d else '', 'x': '', 'img': absu(im.group(1)) if im else ''})
    return out

for lg, sec in SEC.items():
    items, how = [], ''
    for u, f in ((f'https://stat.uz/{sec}?format=feed&type=rss', rss), (f'https://stat.uz/{sec}', lambda x: page(x, sec))):
        s, c, x = get(u)
        if DIAG: print(f'--- {lg} {u}\n{s} {c} {len(x)}\n{x[:1200]}\n')
        if s == 200:
            try: items = f(x)
            except Exception as e: print('oʻqilmadi', u, e)
        if items: how = u; break
    if items:
        json.dump({'at': int(time.time()), 'src': how, 'items': items[:20]}, open(os.path.join(OUT, lg + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print(f'{lg}: {len(items)} ta yangilik ({how})')
    else: print(f'{lg}: yangilik olinmadi, eski nusxa qoladi')
