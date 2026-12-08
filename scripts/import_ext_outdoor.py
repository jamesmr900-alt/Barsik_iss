"""Уличные светильники другого производителя → data/ext-pool.json (kind 'уличный') — образцы для категории «Уличные» игры «Найди похожий».
Собрано в браузере заказчика (из песочницы сайт закрыт): разделы Odeon Light svetilniki/ulichnye, landshaftnye, gruntovye, sadovo-parkovye.
  python3 scripts/import_ext_outdoor.py <файл.tsv>   (строки: slug<TAB>название<TAB>файл картинки без -345x345)"""
import json, re, sys, hashlib
site = 'odeonlightrussia.ru'
pool = json.load(open('data/ext-pool.json'))
have = {r['id'] for r in pool}
SUB = [('грунт', 'грунтовый, встраиваемый в землю'), ('ландшафт', 'ландшафтный, на колышке'), ('фасад|архитектур', 'фасадная подсветка'),
       ('подвесн', 'подвесной'), ('настенн', 'настенный'), ('наземн|наполь', 'наземный столбик'), ('встраив', 'встраиваемый'), ('потолоч', 'потолочный')]
n = 0
for line in open(sys.argv[1], encoding='utf-8'):
    p = line.rstrip('\n').split('\t')
    if len(p) < 3 or not p[2]: continue
    slug, nm, f = p[:3]
    pid = site.split('.')[0] + '-' + hashlib.md5(slug.encode()).hexdigest()[:8]
    if pid in have: continue
    sub = next((d for rx, d in SUB if re.search(rx, nm, re.I)), 'уличный')
    img = 'https://odeonlightrussia.ru/image/cache/catalog/produkts/' + re.sub(r'(\.\w+)$', r'-345x345\1', f)
    pool.append({'id': pid, 'site': site, 'name': nm, 'desc': ('уличный, ' + sub if sub != 'уличный' else 'уличный') + ', IP44–IP65', 'img': img, 'url': 'https://odeonlightrussia.ru/' + slug, 'kind': 'уличный', 'seed': []})
    have.add(pid); n += 1
json.dump(pool, open('data/ext-pool.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('добавлено', n, 'всего', len(pool))
