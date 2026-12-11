"""stat.uz «Qoʻmita yangiliklari» nusxasi (Stat uz bosh sahifasi uchun).
news/<til>.json: oxirgi 12 ta yangilik (sarlavha, havola, sana, kichik rasm); news/img/<nom>.webp: kichik rasmlar.
Hammasi yangiliklar roʻyxati sahifasidan olinadi. Sahifa ochilmasa eski nusxa qoladi."""
import glob, hashlib, html, io, json, os, re, sys, time, urllib.request
OUT = sys.argv[1]; IMG = os.path.join(OUT, 'img'); os.makedirs(IMG, exist_ok=True)
for f in glob.glob(os.path.join(OUT, '_sample*')): os.remove(f)
SEC = {'uz': '/uz/matbuot-markazi/qo-mita-yangiliklar', 'ru': '/ru/press-tsentr/novosti-goskomstata', 'en': '/en/press-center/news-of-committee'}
UA = {'User-Agent': 'Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Mobile Safari/537.36', 'Accept-Language': 'uz,ru;q=0.8,en;q=0.6'}
N = 12
try:
    from PIL import Image
except Exception:
    Image = None; print('Pillow yoʻq: rasmlarsiz')

def get(u, raw=False):
    err = ''
    for t in range(2):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40) as r:
                b = r.read(12 << 20); return r.status, b if raw else b.decode('utf-8', 'replace')
        except Exception as e:
            err = f'{type(e).__name__}: {e}'; time.sleep(2)
    return 0, err

def clean(s): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s or ''))).strip()

RAW = {}
def thumb(src, big=False):
    """Kichik rasm 360×270 (4:3) yoki katta rasm 720×405 (16:9, bosh sahifadagi asosiy yangilik uchun), webp.
    Bir xil rasm uch tilda bitta fayl boʻladi."""
    if not src or not Image: return ''
    name = hashlib.sha1(src.encode()).hexdigest()[:14] + ('L' if big else '') + '.webp'; p = os.path.join(IMG, name)
    if os.path.exists(p): return name
    if src not in RAW:
        s, b = get('https://stat.uz' + src if src.startswith('/') else src, raw=True)
        RAW[src] = b if s == 200 else None
    b = RAW[src]
    if not b: return ''
    try:
        im = Image.open(io.BytesIO(b)).convert('RGB'); w, h = im.size; r = 16 / 9 if big else 4 / 3
        if w / h > r: c = int(h * r); im = im.crop(((w - c) // 2, 0, (w - c) // 2 + c, h))
        else: c = int(w / r); im = im.crop((0, (h - c) // 2, w, (h - c) // 2 + c))
        im.resize((720, 405) if big else (360, 270), Image.LANCZOS).save(p, 'WEBP', quality=74 if big else 72, method=6); return name
    except Exception as e:
        print('rasm boʻlmadi', src, e); return ''

MON = {w: n for n, ws in enumerate([('янв', 'jan'), ('фев', 'feb'), ('мар', 'mar'), ('апр', 'apr'), ('мая', 'май', 'may'), ('июн', 'jun'), ('июл', 'jul'), ('авг', 'aug'), ('сен', 'sep'), ('окт', 'oct'), ('ноя', 'nov'), ('дек', 'dec')], 1) for w in ws}
def date(blk):
    m = re.search(r'text-gray-600[^>]*>\s*([^<•]+)', blk); t = m.group(1).strip().lower() if m else ''
    m = re.search(r'(\d{2})/(\d{2})/(\d{4})', t)
    if m: return f'{m.group(3)}-{m.group(2)}-{m.group(1)}'
    m = re.search(r'(\d{1,2})\s+([^\s\d]+)\s+(\d{4})', t)
    if m:
        n = next((v for k, v in MON.items() if m.group(2).startswith(k)), 0)
        if n: return f'{m.group(3)}-{n:02d}-{int(m.group(1)):02d}'
    return ''

def listing(x, sec):
    bg = dict(re.findall(r"#ratio-image-(\d+)\s*\{\s*background-image:\s*url\('([^']+)'\)", x))
    out, seen = [], set()
    for blk in re.split(r'itemprop="blogPost"', x)[1:]:
        m = re.search(r'<h2[^>]*itemprop="name"[^>]*>\s*<a href="(' + re.escape(sec) + r'/(\d+)-[^"]*)"[^>]*>(.*?)</a>', blk, re.S)
        if not m or m.group(2) in seen: continue
        i = m.group(2); seen.add(i)
        out.append({'id': i, 't': clean(m.group(3)), 'u': 'https://stat.uz' + m.group(1), 'd': date(blk), 'src': bg.get(i, '')})
    return out

def main():
    used = set()
    for lg, sec in SEC.items():
        p = os.path.join(OUT, lg + '.json')
        s, x = get('https://stat.uz' + sec)
        items = listing(x, sec)[:N] if s == 200 else []
        if not items:
            print(f'{lg}: yangiliklar olinmadi ({s}), eski nusxa qoladi')
            try:
                for o in json.load(open(p, encoding='utf-8'))['items']: used.update((o.get('img', ''), o.get('big', '')))
            except Exception: pass
            continue
        for n, it in enumerate(items):
            src = it.pop('src'); it['img'] = thumb(src); used.add(it['img'])
            if n < 3:
                it['big'] = thumb(src, True); used.add(it['big'])
        json.dump({'at': int(time.time()), 'src': 'https://stat.uz' + sec, 'items': items}, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print(f'{lg}: {len(items)} ta yangilik, sanasi bor {sum(1 for i in items if i["d"])}, rasmi bor {sum(1 for i in items if i["img"])}')
    for f in glob.glob(os.path.join(IMG, '*.webp')):
        if os.path.basename(f) not in used: os.remove(f)

if __name__ == '__main__': main()
