"""Выгрузка турнира «Найди похожий» в Excel.
Вход: ответ /api/game?op=export (JSON) и /api/game?op=final (JSON). Выход: xlsx с листами
«Итоги», «Ответы» (каждое действие), «Честная игра» (темп, позиция выбора, совпадение с большинством), «Образцы».
python3 tools/tournament/export_xlsx.py export.json final.json out.xlsx"""
import json, sys, statistics, collections, datetime as dt
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

ex, fin, out = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])), sys.argv[3]
ROOT = __file__.rsplit('/tools/', 1)[0]
names = {}
for f in ('data/ext-pool.json', 'data/ext-refs.json'):
    try:
        for r in json.load(open(f'{ROOT}/{f}')): names['ext:' + r['id']] = r
    except Exception: pass
cat = {}; grp = {}
try:
    C = json.load(open(f'{ROOT}/data/catalog.json'))
    for r in (C if isinstance(C, list) else C.get('items', [])): cat[r.get('a')] = r.get('n', ''); grp[r.get('a')] = r.get('g', '')
except Exception: pass
P = ex.get('players', {})
pname = lambda n: (P.get(n) or {}).get('name', '')
pnick = lambda n: (P.get(n) or {}).get('nick', n)
MSK = dt.timezone(dt.timedelta(hours=3))
ts = lambda t: dt.datetime.fromtimestamp(t / 1000, MSK).replace(tzinfo=None)

# действия с учётом отмен: {undo:1} гасит последнее неотменённое действие того же игрока
rows = []
for d in sorted(ex['days']):
    L = ex['days'][d]['log']; live = []
    for e in L:
        if e.get('undo'):
            for o in reversed(live):
                if o['nick'] == e['nick'] and not o.get('_undone'): o['_undone'] = 1; break
            continue
        e = dict(e, day=d); live.append(e)
    rows += live
by_ref = collections.defaultdict(list)
for e in rows:
    if not e.get('_undone') and not e.get('skip') and not e.get('photo'): by_ref[(e['day'], e['ref'])].append(e)

wb = Workbook(); H = Font(bold=True, name='Arial'); F = Font(name='Arial'); FILL = PatternFill('solid', fgColor='F3E7CE')
def sheet(ws, head, data, widths):
    ws.append(head)
    for c in ws[1]: c.font = H; c.fill = FILL; c.alignment = Alignment(wrap_text=True, vertical='top')
    for r in data: ws.append(r)
    for row in ws.iter_rows(min_row=2):
        for c in row: c.font = F
    for i, w in enumerate(widths, 1): ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = 'A2'; ws.auto_filter.ref = ws.dimensions

ws = wb.active; ws.title = 'Итоги'
prize = {1: '15 микоинов', 2: '10 микоинов', 3: '5 микоинов'}
sheet(ws, ['Место', 'Ник', 'Имя и фамилия', 'Баллы', 'Ответов', 'Приз'],
      [[r['place'], r['nick'], r['name'], r['points'], r['answers'], prize.get(r['place'], '')] for r in fin.get('rows', [])], [8, 22, 28, 10, 10, 16])

ws = wb.create_sheet('Ответы')
data, prev = [], {}
for e in sorted(rows, key=lambda e: e['t']):
    n = e['nick']; gap = round((e['t'] - prev[(n, e['day'])]) / 1000, 1) if (n, e['day']) in prev else None; prev[(n, e['day'])] = e['t']
    R = names.get(e['ref'], {}); kind = 'пропуск' if e.get('skip') else 'замена (нет фото)' if e.get('photo') else 'свой вариант' if e.get('own') else 'ни один' if e.get('choice') == '-' else 'выбор из 4'
    oth = [o for o in by_ref.get((e['day'], e['ref']), []) if o['nick'] != n]
    maj = ''
    if not e.get('skip') and not e.get('photo') and len(oth) >= 3:
        same = sum(1 for o in oth if o.get('choice') == e.get('choice')); maj = f'{same} из {len(oth)}'
    sh = e.get('shown') or []
    data.append([e['day'], ts(e['t']), pnick(n), pname(n), e['ref'], R.get('name', ''), R.get('site', ''), R.get('url', ''), kind,
                 '' if e.get('skip') or e.get('photo') else e.get('choice'), cat.get(e.get('choice'), ''), e.get('pos', ''),
                 *(sh + [''] * 4)[:4], e.get('pts', 0), maj, gap, 'отменено игроком' if e.get('_undone') else ''])
sheet(ws, ['День', 'Время (МСК)', 'Ник', 'Имя', 'Образец (код)', 'Образец', 'Сайт', 'Ссылка', 'Действие', 'Выбор (артикул)', 'Выбор (название)', 'Позиция выбора (1–4)',
           'Вариант 1', 'Вариант 2', 'Вариант 3', 'Вариант 4', 'Баллы сразу', 'Так же ответили (из других)', 'Секунд с прошлого действия', 'Отмена'],
      data, [11, 17, 16, 22, 30, 40, 16, 30, 16, 18, 30, 10, 16, 16, 16, 16, 8, 12, 10, 14])
for r in ws.iter_rows(min_row=2, min_col=2, max_col=2):
    for c in r: c.number_format = 'DD.MM.YYYY HH:MM:SS'

ws = wb.create_sheet('Честная игра')
st = collections.defaultdict(lambda: {'ans': 0, 'gaps': [], 'pos': collections.Counter(), 'none': 0, 'own': 0, 'maj': [0, 0], 'skip': 0, 'undo': 0})
for e in sorted(rows, key=lambda e: e['t']):
    s = st[e['nick']]
    if e.get('_undone'): s['undo'] += 1; continue
    if e.get('skip') or e.get('photo'): s['skip'] += 1; continue
    s['ans'] += 1
    if e.get('own'): s['own'] += 1
    elif e.get('choice') == '-': s['none'] += 1
    elif e.get('pos'): s['pos'][e['pos']] += 1
    oth = [o for o in by_ref.get((e['day'], e['ref']), []) if o['nick'] != e['nick']]
    if len(oth) >= 3: s['maj'][1] += 1; s['maj'][0] += 1 if sum(o.get('choice') == e.get('choice') for o in oth) / len(oth) > 0.5 else 0
gaps = collections.defaultdict(list); last = {}
for e in sorted(rows, key=lambda e: e['t']):
    k = (e['nick'], e['day'])
    if k in last: gaps[e['nick']].append((e['t'] - last[k]) / 1000)
    last[k] = e['t']
out_rows = []
for n, s in st.items():
    g = gaps.get(n, []); pc = sum(s['pos'].values()) or 1; top = max(s['pos'].values()) / pc if s['pos'] else 0
    fast = sum(1 for x in g if x < 3) / len(g) if g else 0
    flag = []
    if g and statistics.median(g) < 4: flag.append('очень быстро (медиана < 4 с)')
    if fast > 0.3: flag.append('> 30 % ответов быстрее 3 с')
    if s['pos'] and top > 0.6 and pc >= 20: flag.append(f'чаще всего одна позиция ({max(s["pos"], key=s["pos"].get)}-я) — {round(top * 100)} %')
    out_rows.append([pnick(n), pname(n), s['ans'], s['own'], s['none'], s['skip'], s['undo'], round(statistics.median(g), 1) if g else '', round(fast * 100) if g else '',
                     *[round(s['pos'][i] * 100 / pc) for i in (1, 2, 3, 4)], f"{s['maj'][0]} из {s['maj'][1]}" if s['maj'][1] else '', '; '.join(flag) or 'нет замечаний'])
out_rows.sort(key=lambda r: -r[2])
sheet(ws, ['Ник', 'Имя', 'Ответов', 'Своих вариантов', '«Ни один»', 'Пропусков и замен', 'Отмен', 'Медиана между ответами, с', 'Быстрее 3 с, %',
           'Позиция 1, %', 'Позиция 2, %', 'Позиция 3, %', 'Позиция 4, %', 'Совпал с большинством', 'На что обратить внимание'],
      out_rows, [16, 22, 9, 9, 9, 10, 7, 12, 10, 9, 9, 9, 9, 14, 50])
ws.append([]); ws.append(['Как читать: позиция выбора 1–4 — место выбранного варианта среди четырёх показанных (с 14.12 — из записи турнира, за 10–11.12 — восстановлено по памяти аналогов: тот же образец, тот же выбор, время ±15 с). Наугад обычно видно по очень коротким паузам и одной и той же позиции. «Совпал с большинством» — образцы, где ответили ещё ≥ 3 человека.'])

ws = wb.create_sheet('Образцы')
cnt = collections.Counter(); ch = collections.defaultdict(collections.Counter)
for (d, ref), L in by_ref.items():
    for e in L: cnt[ref] += 1; ch[ref][e.get('choice')] += 1
sheet(ws, ['Образец (код)', 'Образец', 'Сайт', 'Ссылка на товар', 'Фото', 'Ответов', 'Самый частый выбор', 'Сколько раз', 'Все выборы'],
      [[r, names.get(r, {}).get('name', ''), names.get(r, {}).get('site', ''), names.get(r, {}).get('url', ''), names.get(r, {}).get('img', ''), cnt[r], ch[r].most_common(1)[0][0], ch[r].most_common(1)[0][1], ', '.join(f'{a} ×{k}' for a, k in ch[r].most_common())] for r in sorted(cnt, key=lambda r: -cnt[r])],
      [30, 45, 18, 30, 16, 9, 20, 10, 60])
# ссылки кликабельные: «Ссылка на товар» и «Фото» здесь, «Ссылка» — в «Ответах»
def links(sh, col, text=None):
    for (c,) in sh.iter_rows(min_row=2, min_col=col, max_col=col):
        if isinstance(c.value, str) and c.value.startswith('http'):
            c.hyperlink = c.value; c.font = Font(color='1F5FBF', underline='single')
            if text: c.value = text
links(ws, 4, 'открыть'); links(ws, 5, 'фото'); links(wb['Ответы'], 8, 'открыть')
# артикулы Maytoni: у линеек Maytoni — страница товара на maytoni.ru, у Freya и других — фото из базы комплектатора; отдельная колонка «Фото …»
import os
PH = {f[:-5] for f in os.listdir(f'{ROOT}/data/ph') if f.endswith('.webp')} if os.path.isdir(f'{ROOT}/data/ph') else set()
import re
safe = lambda a: re.sub(r'[^A-Za-z0-9._-]', '_', str(a))   # как на сайте (js/analogs.js)
photo = lambda a: f'https://barsikiss.vercel.app/data/ph/{safe(a)}.webp' if safe(a) in PH else ''
page = lambda a: f'https://maytoni.ru/product/{a.lower()}/' if grp.get(a) in ('Technical', 'Decor', 'Outdoor', 'Ledstrip', 'Control') else photo(a)
def art_links(sh, cols, photo_col_title):
    nc = sh.max_column + 1; h = sh.cell(row=1, column=nc, value=photo_col_title); from copy import copy; h.font = copy(sh.cell(row=1, column=1).font); h.fill = copy(sh.cell(row=1, column=1).fill)
    sh.column_dimensions[get_column_letter(nc)].width = 12
    for row in sh.iter_rows(min_row=2):
        for col in cols:
            c = row[col - 1]; a = c.value
            if isinstance(a, str) and a and a != '-':
                u = page(a)
                if u: c.hyperlink = u; c.font = Font(color='1F5FBF', underline='single')
        a = row[cols[0] - 1].value
        if isinstance(a, str) and photo(a):
            f = sh.cell(row=row[0].row, column=nc, value='фото'); f.hyperlink = photo(a); f.font = Font(color='1F5FBF', underline='single')
art_links(wb['Ответы'], [10, 13, 14, 15, 16], 'Фото выбора')
art_links(ws, [7], 'Фото частого выбора')
ws.freeze_panes = 'B2'; ws.auto_filter.ref = ws.dimensions
wb.save(out); print('ok', out, 'действий', len(rows), 'игроков', len(st))
