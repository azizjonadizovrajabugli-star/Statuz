"""Vaqtincha: stat.uz nashrlar sahifalarining namunasini saqlash (tahlil uchun)."""
import os, sys, urllib.request, time
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
UA = {'User-Agent': 'Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Mobile Safari/537.36'}
P = {
 'uz': {'nashr': '/uz/nashrlar', 'risola': '/uz/nashrlar-menu/risolalar', 'info': '/uz/nashrlar-menu/infrografikalar', 'ntaq': '/uz/nashrlar-menu/nashrlar-taqvimi', 'ptaq': '/uz/nashrlar-menu/press-relizlar-taqvimi', 'pr': '/uz/default/press-relizlar/66208-2026-yil', 'axb': '/uz/default/choraklik-natijalar/68177-2026', 'elon': '/uz/matbuot-markazi/e-lonlarr', 'rst': '/uz/rasmiy-statistika/rasmiy-statistika-kalendari'},
 'ru': {'nashr': '/ru/publikatsii', 'risola': '/ru/2020-11-09-05-58-49/broshyury', 'info': '/ru/2020-11-09-05-58-49/infografiki', 'ntaq': '/ru/2020-11-09-05-58-49/2020-11-19-08-56-38', 'ptaq': '/ru/2020-11-09-05-58-49/2021-01-07-10-22-36', 'pr': '/ru/default/press-relizy/66210-2026-god', 'axb': '/ru/default/ezhekvartal-nye-doklady/68179-2026', 'elon': '/ru/press-tsentr/obyavleniyaya', 'rst': '/ru/ofitsialnaya-statistika/kalendar-ofitsial-naya-statistika'},
 'en': {'nashr': '/en/publications', 'risola': '/en/2020-11-09-06-11-08/brochure', 'info': '/en/2020-11-09-06-11-08/infographics', 'ntaq': '/en/2020-11-09-06-11-08/calendar-of-publication', 'ptaq': '/en/2020-11-09-06-11-08/press-releases-calendar', 'pr': '/en/default/press-relizlar/66211-for-2026-year', 'elon': '/en/press-center/announcementss', 'rst': '/en/official-statistics/official-statistics-calendar'}}
for lg, d in P.items():
    for k, u in d.items():
        try:
            with urllib.request.urlopen(urllib.request.Request('https://stat.uz' + u, headers=UA), timeout=40) as r: b = r.read(8 << 20)
            open(os.path.join(OUT, f'_sample_p_{lg}_{k}.html'), 'wb').write(b); print(lg, k, len(b))
        except Exception as e: print(lg, k, 'XATO', e)
        time.sleep(0.5)
