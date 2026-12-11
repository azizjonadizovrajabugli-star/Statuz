"""stat.uz «Nashrlar» va «Eʼlonlar» nusxasi (Stat uz «Matbuot» boʻlimi uchun).
news/pub_<til>.json: press-relizlar (har mavzuning oxirgi oyi), axborotnomalar (oxirgi chorak), risolalar,
statistik toʻplamlar, taqvimlar (PDF) va eʼlonlar. Fayllarning oʻzi koʻchirilmaydi – faqat havolalar.
Biror sahifa ochilmasa, oʻsha qism uchun eski nusxa qoladi."""
import json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from news import get, clean, date

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LOCAL = sys.argv[2] if len(sys.argv) > 2 else ''   # sinov: namunalar papkasi
P = {
 'uz': {'nashr': '/uz/nashrlar', 'risola': '/uz/nashrlar-menu/risolalar', 'ntaq': '/uz/nashrlar-menu/nashrlar-taqvimi', 'ptaq': '/uz/nashrlar-menu/press-relizlar-taqvimi', 'pr': '/uz/default/press-relizlar/66208-2026-yil', 'axb': '/uz/default/choraklik-natijalar/68177-2026', 'elon': '/uz/matbuot-markazi/e-lonlarr', 'rst': '/uz/rasmiy-statistika/rasmiy-statistika-kalendari'},
 'ru': {'nashr': '/ru/publikatsii', 'risola': '/ru/2020-11-09-05-58-49/broshyury', 'ntaq': '/ru/2020-11-09-05-58-49/2020-11-19-08-56-38', 'ptaq': '/ru/2020-11-09-05-58-49/2021-01-07-10-22-36', 'pr': '/ru/default/press-relizy/66210-2026-god', 'axb': '/ru/default/ezhekvartal-nye-doklady/68179-2026', 'elon': '/ru/press-tsentr/obyavleniyaya', 'rst': '/ru/ofitsialnaya-statistika/kalendar-ofitsial-naya-statistika'},
 'en': {'nashr': '/en/publications', 'risola': '/en/2020-11-09-06-11-08/brochure', 'ntaq': '/en/2020-11-09-06-11-08/calendar-of-publication', 'ptaq': '/en/2020-11-09-06-11-08/press-releases-calendar', 'pr': '/en/default/press-relizlar/66211-for-2026-year', 'elon': '/en/press-center/announcementss', 'rst': '/en/official-statistics/official-statistics-calendar'}}
FILE = re.compile(r'\.(pdf|xlsx?|docx?|zip|rar)(\?|$)', re.I)

def page(lg, k, q=''):
    if LOCAL:
        f = os.path.join(LOCAL, f'_sample_p_{lg}_{k}.html')
        return (200, open(f, encoding='utf-8').read()) if not q and os.path.exists(f) else (0, '')
    return get('https://stat.uz' + P[lg][k] + q)

def main_part(x):
    m = re.search(r'<main.*?</main>', x, re.S); b = m.group(0) if m else x
    return re.sub(r'<(style|script)\b.*?</\1>', '', b, flags=re.S)

def absu(u): return 'https://stat.uz' + u if u.startswith('/') else u

def files(b):
    """Hujjat havolalari: (nom, havola). «Yuklab olish», «ochish» kabi takroriy tugmalar tashlab yuboriladi."""
    out, seen = [], set()
    for at, t in re.findall(r'<a\s([^>]*)>(.*?)</a>', b, re.S):
        h = re.search(r'href="([^"]+)"', at)
        if not h: continue
        u = h.group(1).replace('&amp;', '&'); t = clean(t)
        if not FILE.search(u) or 'preview=' in u or not t or u in seen: continue
        if re.fullmatch(r'(?i)yuklab olish|ochish|ko.rish|скачать|открыть|просмотр|download|open|view', t): continue
        seen.add(u); out.append({'t': t, 'u': absu(u)})
    return out

def press(x):
    """Press-relizlar: mavzu → oylar → fayllar. Har mavzudan faqat eng soʻnggi oy olinadi."""
    b = main_part(x); out = []; cur = mon = None
    for t in re.finditer(r'<th[^>]*>(.*?)</th>|<td colspan="2"[^>]*>(.*?)</td>|<a\s([^>]*)>(.*?)</a>', b, re.S):
        if t.group(1) is not None:
            cur = {'t': clean(t.group(1)), 'm': []}; out.append(cur); mon = None
        elif t.group(2) is not None:
            if cur is not None: mon = {'m': clean(t.group(2)), 'f': []}; cur['m'].append(mon)
        else:
            h = re.search(r'href="([^"]+)"', t.group(3)); n = clean(t.group(4))
            if not h or not n or not FILE.search(h.group(1)) or cur is None: continue
            if mon is None: mon = {'m': '', 'f': []}; cur['m'].append(mon)
            u = absu(h.group(1))
            if all(f['u'] != u for f in mon['f']): mon['f'].append({'t': n, 'u': u})
    res = []
    for c in out:
        m = next((m for m in c['m'] if m['f']), None)
        if m: res.append({'t': c['t'], 'm': m['m'], 'f': m['f'][:6]})
    return res

def quarters(x):
    """Axborotnomalar: choraklar varaqlarda; toʻla boʻlgan eng soʻnggi chorak."""
    b = main_part(x)
    tabs = [clean(t) for t in re.findall(r'role="tab"[^>]*>(.*?)</a>', b, re.S)]
    panes = re.split(r'class="tab-pane', b)[1:]
    best = None
    for i, p in enumerate(panes):
        f = files(p)
        if f:
            def key(x):
                m = re.match(r'\s*(\d+)(?:[.-](\d+))?', x['t']); return (int(m.group(1)), int(m.group(2) or 0)) if m else (999, 0)
            y = re.search(r'/files/\d+/[^/]*?(20\d\d)', f[0]['u'])
            best = {'t': tabs[i] if i < len(tabs) else '', 'y': y.group(1) if y else '', 'f': sorted(f, key=key)}
    return best

def brochures(x):
    """Risolalar: yil papkalari boʻyicha, oxirgi ikki yil, yangisi birinchi."""
    g = {}
    for f in files(main_part(x)):
        m = re.search(r'/files/\d+/[^/]*?(\d{4})[^/]*/', f['u']); y = m.group(1) if m else ''
        g.setdefault(y, []).append(f)
    ys = sorted([y for y in g if y], reverse=True)[:2]
    return [{'t': y, 'f': list(reversed(g[y]))} for y in ys]

def books(x):
    b = main_part(x)
    return [{'t': clean(t), 'u': absu(u)} for u, t in re.findall(r'<a href="([^"]+)"[^>]*class="[^"]*list-row[^"]*"[^>]*>(.*?)</a>', b, re.S) if clean(t)]

def calpdf(x):
    m = re.search(r'viewer\.html\?file=([^"&]+)', x)
    if m:
        from urllib.parse import unquote
        return unquote(m.group(1))
    f = files(main_part(x)); return f[0]['u'] if f else ''

def notices(x, sec):
    out, seen = [], set()
    for blk in re.split(r'itemprop="blogPost"', x)[1:]:
        m = re.search(r'<h2[^>]*itemprop="name"[^>]*>\s*<a href="(' + re.escape(sec) + r'/(\d+)-[^"]*)"[^>]*>(.*?)</a>', blk, re.S)
        if not m or m.group(2) in seen: continue
        seen.add(m.group(2))
        it = re.search(r'item-introtext">(.*?)<p class="readmore"', blk, re.S)
        ex = clean(it.group(1)) if it else ''
        if len(ex) > 280: ex = ex[:277].rsplit(' ', 1)[0] + '…'
        out.append({'t': clean(m.group(3)), 'u': 'https://stat.uz' + m.group(1), 'd': date(blk), 'x': ex})
    return out[:15]

def main():
    for lg, d in P.items():
        p = os.path.join(OUT, f'pub_{lg}.json')
        try: old = json.load(open(p, encoding='utf-8'))
        except Exception: old = {}
        res = {'at': int(time.time()), 'src': {k: 'https://stat.uz' + v for k, v in d.items()}}
        def take(key, fn, *a):
            s, x = page(lg, *a)
            v = fn(x) if s == 200 else None
            if v: res[key] = v
            elif key in old: res[key] = old[key]; print(f'{lg} {key}: olinmadi ({s}), eski nusxa')
        take('pr', press, 'pr')
        if 'axb' in d: take('axb', quarters, 'axb')
        take('ris', brochures, 'risola')
        s, x = page(lg, 'nashr')
        if s == 200:
            bk = books(x); s2, x2 = page(lg, 'nashr', '?start=10')
            if s2 == 200: bk += [b for b in books(x2) if all(b['u'] != c['u'] for c in bk)]
            if bk: res['tup'] = bk
        if 'tup' not in res and 'tup' in old: res['tup'] = old['tup']
        cal = []
        for k in ('ntaq', 'ptaq', 'rst'):
            s, x = page(lg, k); u = calpdf(x) if s == 200 else ''
            if not u: u = next((c['u'] for c in old.get('cal', []) if c['k'] == k), '')
            if u: cal.append({'k': k, 'u': u})
        res['cal'] = cal
        take('elon', lambda x: notices(x, d['elon']), 'elon')
        json.dump(res, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print(lg, {k: len(v) if isinstance(v, list) else (len(v.get('f', [])) if isinstance(v, dict) else v) for k, v in res.items() if k not in ('src',)})

if __name__ == '__main__': main()
