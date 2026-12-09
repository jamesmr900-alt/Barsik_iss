#!/usr/bin/env python3
"""Таблица назначений профилей (проверена заказчиком 09.12.2026) → js/profiles-db.js (window.MT_PROFILES).
Источник: tools/profiles/Профили_назначения.xlsx, лист «Профили». Запуск: python3 scripts/build_profiles.py"""
import json, re, sys, openpyxl
SRC = sys.argv[1] if len(sys.argv) > 1 else 'tools/profiles/Профили_назначения.xlsx'
ws = openpyxl.load_workbook(SRC)['Профили']
hdr = [c.value for c in ws[1]]
PUR = {'подсветка стены': 'настенная', 'стене': 'настенная', 'утопленная подсвека': 'утопленная подсветка'}
def split(v): return [s.strip() for s in re.split(r',\s*(?![^()]*\))', str(v or '')) if s.strip()]
def none(v): v = str(v or '').strip(); return '' if v.lower() in ('', 'нет', 'не нужны', '—', '-', 'none') else v
out = {}
for row in ws.iter_rows(min_row=2, values_only=True):
    d = dict(zip(hdr, row)); a = str(d['Артикул']).strip()
    if not a or a == 'None': continue
    pur = []
    for p in split(d['Назначение — черновик']):
        p = PUR.get(p.lower(), p)
        if p not in pur: pur.append(p)
    base = split(d['Основание'])
    chk = str(d.get('Что проверить') or '')
    rec = {'pur': pur, 'base': base, 'fl': str(d['Фланец'] or '—'), 'mw': float(str(d['Ширина ленты до, мм']).replace(',', '.')) if d['Ширина ленты до, мм'] else None,
           'heat': float(re.sub(r'[^\d.,]', '', str(d['Тепло, Вт/м'])).replace(',', '.')) if d['Тепло, Вт/м'] and re.search(r'\d', str(d['Тепло, Вт/м'])) else None,
           'df': str(d['Рассеиватель в комплекте'] or '').startswith('да'), 'ecIn': str(d['Заглушки в комплекте'] or '').startswith('да'),
           'ec': none(d['Заглушки (артикул)']), 'mt': none(d['Крепления (артикул)']), 'se': d['Вид по прайсу'] or ''}
    if rec['mt'].startswith('ALM-3535R-1MT'): rec['mt'] = ''; rec['mtAny'] = ['ALM-3535R-1MT', 'ALM-3535R-2MT', 'ALM-3535R-3MT', 'ALM-3535R-4MT']
    if a.startswith('ALM-3535R'): rec['dfA'] = 'ALM-3535R-DF'; rec['hangAny'] = ['ALM-3535R-P-2M', 'ALM-3535R-P-4M', 'ALM-3535R-PE-2M']
    if 'Подвесы' in chk:
        rec['hang'] = {'Черный': '642045', '*': 'ALM-P-2000'}
        rec['conn'] = {'corner': 'ALM-C-90', 'straight': 'ALM-C-180', 'per': 2 if '2 шт на 1 соед' in chk else 1}
    if 'редкий выбор' in str(d['Основание'] or '') or a == 'ALM-1202-S-2M': rec['rare'] = True; rec['base'] = ['любое']
    desc = str(d.get('Описание из инструкции') or '')
    m = re.search(r'Ставить[^.]*\.', desc)
    if m: rec['note'] = m.group(0)
    out[a] = rec
js = '/* Таблица назначений профилей для ленты (scripts/build_profiles.py из tools/profiles/Профили_назначения.xlsx, проверена заказчиком). Не править руками. */\nwindow.MT_PROFILES = ' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';\n'
open('js/profiles-db.js', 'w').write(js)
print(len(out), 'профилей →', 'js/profiles-db.js', len(js), 'байт')
import collections; print(collections.Counter(p for r in out.values() for p in r['pur']).most_common())
print(collections.Counter(p for r in out.values() for p in r['base']).most_common())
