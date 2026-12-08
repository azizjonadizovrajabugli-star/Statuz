"""SIAT (siat.stat.uz) jadvallarining kunlik nusxasi: ids.txt → siat/<id>.json. Ochilmagan jadvalning eski nusxasi qoladi."""
import concurrent.futures as cf, json, os, sys, time, urllib.request
OUT = sys.argv[1]; IDS = [x.strip() for x in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ids.txt')) if x.strip()]
os.makedirs(OUT, exist_ok=True)
def get(i):
    for host in ('api.siat.stat.uz', 'siat.stat.uz'):
        for t in range(2):
            try:
                q = urllib.request.Request(f'https://{host}/media/uploads/sdmx/sdmx_data_{i}.json', headers={'User-Agent': 'Mozilla/5.0 StatUz'})
                with urllib.request.urlopen(q, timeout=45) as r: b = r.read(16 << 20)
                j = json.loads(b); o = j[0] if isinstance(j, list) else j
                if not isinstance(o.get('data'), list): raise ValueError('format')
                tmp = os.path.join(OUT, i + '.tmp'); json.dump(j, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); os.replace(tmp, os.path.join(OUT, i + '.json')); return i, len(b), ''
            except Exception as e: err = f'{type(e).__name__}: {e}'; time.sleep(1)
    return i, 0, err
with cf.ThreadPoolExecutor(6) as ex: R = list(ex.map(get, IDS))
ok = [r for r in R if r[1]]; print(f'{len(ok)}/{len(R)} jadval, {sum(r[1] for r in ok) / 1e6:.1f} MB')
for r in R:
    if not r[1]: print('ochilmadi', r[0], r[2][:120])
