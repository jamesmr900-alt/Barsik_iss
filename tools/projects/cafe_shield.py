#!/usr/bin/env python3
"""Щит кафе (восстановление по фото): 4 листа SVG → предпросмотр PNG, затем Visio + PDF (tools/vsdx/svg2vsdx.py)."""
import html, math, os
OUT = os.path.dirname(os.path.abspath(__file__))
W, H = 2400, 1697
esc = lambda s: html.escape(str(s))
FONT = "Arial, 'DejaVu Sans', sans-serif"
PH = {'A': '#c8a200', 'B': '#2e7d32', 'C': '#c62828'}   # цвета фаз как в таблицах заказчика (жёлтая/зелёная/красная)
PHF = {'A': '#fff59d', 'B': '#a5d6a7', 'C': '#ef9a9a'}

# ---------- состав щита (по фото; номиналы — типовые, сверить с маркировкой) ----------
# (обозначение, полюса, номинал, фаза, назначение, примечание)
G3 = [('QF2', 3, 'C25', 'ABC', 'Электроплита 1', ''), ('QF3', 3, 'C25', 'ABC', 'Электроплита 2', ''), ('QF4', 3, 'C25', 'ABC', 'Электроплита 3', 'уточнить: плита или пароконвектомат'),
      ('QF5', 3, 'C16', 'ABC', 'Приточная вентиляция', ''), ('QF6', 3, 'C16', 'ABC', 'Наружный блок кондиционера', 'уточнить'),
      ('QF7', 3, 'C20', 'ABC', 'Посудомоечная машина', 'уточнить'), ('QF8', 3, 'C16', 'ABC', 'Вытяжной зонт кухни', 'уточнить'), ('QF9', 3, 'C16', 'ABC', 'Резерв 3ф', '')]
G1 = [('QF10', 'C10', 'A', 'Щит автоматизации: БП U1 (лента)'), ('QF11', 'C10', 'B', 'Щит автоматизации: БП U2 (лента)'), ('QF12', 'C10', 'C', 'Щит автоматизации: БП U3 (лента)')]
RCD = [  # (обозначение УЗО, фаза, [(QF, номинал, назначение)])
    ('Q1', 'A', [('QF13', 'C20', 'Кофемашина'), ('QF14', 'C16', 'Кофемолка, бар'), ('QF15', 'C16', 'Розетки бар'), ('QF16', 'C16', 'Холодильная витрина бар')]),
    ('Q2', 'B', [('QF17', 'C16', 'Розетки зал 1'), ('QF18', 'C16', 'Розетки зал 2'), ('QF19', 'C16', 'Розетки у окон'), ('QF20', 'C16', 'Подогрев подоконников 1 (Lytko)')]),
    ('Q3', 'C', [('QF21', 'C16', 'Розетки кухня 1'), ('QF22', 'C16', 'Розетки кухня 2'), ('QF23', 'C16', 'Холодильник кухня'), ('QF24', 'C16', 'Морозильный ларь')]),
    ('Q4', 'A', [('QF25', 'C16', 'Водонагреватель'), ('QF26', 'C16', 'Микроволновая печь'), ('QF27', 'C16', 'Розетки мойка'), ('QF28', 'C16', 'Подогрев подоконников 2 (Lytko)')]),
    ('Q5', 'B', [('QF29', 'C16', 'Розетки персонал'), ('QF30', 'C16', 'Розетки санузел'), ('QF31', 'C16', 'Сушилка для рук'), ('QF32', 'C16', 'Резерв')]),
    ('Q6', 'C', [('QF33', 'C16', 'Внутренние блоки кондиционеров'), ('QF34', 'C16', 'Розетки терраса (вход)'), ('QF35', 'C16', 'Резерв')]),
    ('Q7', 'A', [('QF36', 'C16', 'Касса, терминал'), ('QF37', 'C10', 'Роутер, слаботочный шкаф'), ('QF38', 'C16', 'Розетки зал 3'), ('QF39', 'C16', 'Резерв')]),
    ('Q8', 'B', [('QF40', 'C16', 'Ледогенератор'), ('QF41', 'C16', 'Блендеры, бар'), ('QF42', 'C16', 'Розетки бар 2'), ('QF43', 'C16', 'Резерв')]),
    ('Q9', 'C', [('QF44', 'C16', 'Розетки кухня 3'), ('QF45', 'C16', 'Миксер, кухня'), ('QF46', 'C16', 'Тепловая завеса вход'), ('QF47', 'C16', 'Розетки склад'), ('QF48', 'C16', 'Резерв'), ('QF49', 'C16', 'Резерв')]),
]
LIGHT = [('QF50', 'C10', 'A', 'Контроллер WB7, БП U4, WB-UPS', 'питание автоматики'),
         ('QF51', 'C10', 'B', 'Реле R1.COM1: люстры (3 группы)', 'через реле'), ('QF52', 'C10', 'C', 'Реле R1.COM2: трек, вывеска, гирлянда', 'через реле'),
         ('QF53', 'C10', 'A', 'Реле R2.COM1: подвесы Mound (3 группы)', 'через реле'), ('QF54', 'C10', 'B', 'Реле R2.COM2: бра, ступеньки', 'через реле'),
         ('QF55', 'C10', 'C', 'Реле R3.COM1: неон, зеркало и свет с/у', 'через реле'), ('QF56', 'C10', 'A', 'Реле R3.COM2: свет кладовой, резерв', 'через реле'),
         ('QF57', 'C6', 'B', 'Дежурное / аварийное освещение', 'уточнить'), ('QF58', 'C10', 'C', 'Освещение кухни', 'уточнить'),
         ('QF59', 'C10', 'A', 'Освещение коридора, персонал', 'уточнить'), ('QF60', 'C6', 'B', 'Датчики WB-MSW (питание линии)', ''), ('QF61', 'C10', 'C', 'Резерв освещения', ''), ('QF62', 'C10', 'A', 'Резерв освещения', '')]

ROWS = []   # проверка: всё это — по фото, по 1 рейке
STAMP = [('Объект:', 'Кафе «Петровско-Разумовский»'), ('Город:', 'Москва'), ('Клиент:', 'Петр (КТ)'), ('Выполнил:', 'Иванов Сергей'), ('Должность:', 'Инженер по автоматизации'), ('Контакты:', '+79517004700')]
def stamp_svg(W, H, title, page, total, fs=14):
    """штамп листа: объект, лист, город, клиент, исполнитель (данные заказчика)"""
    rows = [STAMP[0], ('Лист:', title)] + STAMP[1:]
    lh = fs * 1.55; w = fs * 46; h = lh * len(rows) + fs * 1.6
    x, y = W - w - 40, H - h - 30
    s = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#eeeeee" stroke="#9e9e9e"/>'
    for i, (k, v) in enumerate(rows):
        s += f'<text x="{x + fs}" y="{y + fs * 1.6 + i * lh}" font-size="{fs}" font-weight="bold" fill="#8b1a1a">{k}</text><text x="{x + fs * 8.5}" y="{y + fs * 1.6 + i * lh}" font-size="{fs}" font-style="italic">{esc(v)}</text>'
    s += f'<text x="{W - 52}" y="{H - 40}" font-size="{fs * 0.8}" text-anchor="end" fill="#777">Страница {page} из {total}</text>'
    return s
def svg(body, title, sub, page, total=5):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}"><rect width="{W}" height="{H}" fill="#fff"/>'
            f'<rect x="20" y="20" width="{W - 40}" height="{H - 40}" fill="none" stroke="#333" stroke-width="2"/>'
            f'<text x="60" y="74" font-size="30" font-weight="bold">{esc(title)}</text><text x="60" y="104" font-size="16" fill="#555">{esc(sub)}</text>{body}{stamp_svg(W, H, title, page, total)}</svg>')

def notes_box(x, y, w, title, lines, fs=15):
    """блок примечаний: заголовок + пункты с переносом строк"""
    out = f'<text x="{x}" y="{y}" font-size="{fs + 3}" font-weight="bold" fill="#c62828">{esc(title)}</text>'; yy = y + fs + 14
    per = int(w / (fs * 0.55))
    for i, ln in enumerate(lines, 1):
        words, cur, first = ln.split(), '', True
        rows = []
        for wd in words:
            if len(cur) + len(wd) + 1 > per: rows.append(cur); cur = wd
            else: cur = (cur + ' ' + wd).strip()
        rows.append(cur)
        for j, r in enumerate(rows):
            out += f'<text x="{x + (0 if j == 0 else 24)}" y="{yy}" font-size="{fs}" fill="#222">{esc((str(i) + ". " if j == 0 else "") + r)}</text>'; yy += fs + 5
        yy += 4
    return out, yy

# ---------- лист 1: однолинейная схема ----------
def sheet1():
    b = ''
    # ввод
    x0, y0 = 90, 190
    b += f'<text x="{x0}" y="{y0}" font-size="17" font-weight="bold">Ввод ~380 В, 3ф, 5 жил (L1 L2 L3 N PE)</text>'
    def brk(x, y, label, poles=1, col='#222'):   # обозначение автомата: вертикаль с наклонным контактом и крестиком
        return (f'<path d="M{x} {y}V{y + 18}L{x + 12} {y + 40}M{x} {y + 44}V{y + 62}" fill="none" stroke="{col}" stroke-width="2"/>'
                f'<path d="M{x - 5} {y + 13}L{x + 5} {y + 23}M{x + 5} {y + 13}L{x - 5} {y + 23}" stroke="{col}" stroke-width="1.6"/>'
                + (f'<text x="{x + 14}" y="{y + 34}" font-size="13" font-weight="bold">{esc(label)}</text>' if label else ''))
    yb = y0 + 30
    b += brk(x0 + 20, yb, 'QF1  4P C63 (вводной)')
    b += f'<rect x="{x0 - 10}" y="{yb + 80}" width="160" height="56" fill="#fff" stroke="#222" stroke-width="2"/><text x="{x0 + 70}" y="{yb + 104}" font-size="14" font-weight="bold" text-anchor="middle">KV1 — реле</text><text x="{x0 + 70}" y="{yb + 124}" font-size="13" text-anchor="middle">контроля напряжения 3ф</text>'
    b += f'<path d="M{x0 + 20} {yb + 62}V{yb + 80}M{x0 + 20} {yb + 136}V{yb + 170}" stroke="#222" stroke-width="2"/>'
    # шины
    ys = {'A': yb + 170, 'B': yb + 186, 'C': yb + 202, 'N': yb + 218, 'PE': yb + 234}
    xe = W - 80
    for k, yv in ys.items():
        c = PH.get(k, '#1565c0' if k == 'N' else '#2e7d32')
        b += f'<path d="M{x0 + 20} {yv}H{xe}" stroke="{c}" stroke-width="{3 if k in PH else 2.5}"{" stroke-dasharray=\"10 5\"" if k == "PE" else ""}/><text x="{x0 - 30}" y="{yv + 5}" font-size="14" font-weight="bold" fill="{c}">{ {"A": "L1 (A)", "B": "L2 (B)", "C": "L3 (C)"}.get(k, k) }</text>'
    # ряды отходящих линий
    def column(x, top, ph, qf, rating, name, rcd=None, ys=ys):
        c = PH.get(ph[0], '#222') if len(ph) == 1 else '#222'
        s = ''
        for p in (ph if len(ph) > 1 else ph):
            s += f'<circle cx="{x}" cy="{ys[p]}" r="3.2" fill="{PH[p]}"/>'
        s += f'<path d="M{x} {min(ys[p] for p in ph)}V{top}" stroke="{c}" stroke-width="2"/>'
        s += brk(x, top, '', col=c)
        s += f'<path d="M{x} {top + 62}V{top + 80}" stroke="{c}" stroke-width="2"/><path d="M{x - 6} {top + 80}L{x} {top + 92}L{x + 6} {top + 80}Z" fill="{c}"/>'
        s += f'<text x="{x - 4}" y="{top + 104}" font-size="12.5" font-weight="bold" transform="rotate(90 {x - 4} {top + 104})">{esc(qf)} {esc(rating)} · {esc(name)}</text>'
        return s
    top1 = ys['PE'] + 40; x = x0 + 70
    for qf, p, r, ph, name, _ in G3:
        b += column(x, top1, 'ABC', qf, r + ' 3P', name); x += 44
    x += 18
    for qf, r, ph, name in G1:
        b += column(x, top1, ph, qf, r, name); x += 36
    x += 18
    # УЗО-секции: УЗО под шиной, под ним группы
    def rcd_block(x, top, q, ph, groups, ys=ys):
        s = ''; c = PH[ph]; xw = x + (len(groups) - 1) * 34
        s += f'<circle cx="{x + (xw - x) / 2}" cy="{ys[ph]}" r="3.2" fill="{c}"/><path d="M{x + (xw - x) / 2} {ys[ph]}V{top}" stroke="{c}" stroke-width="2"/>'
        s += f'<rect x="{x - 14}" y="{top}" width="{xw - x + 28}" height="40" fill="#fff8e1" stroke="#222" stroke-width="1.6"/><text x="{x + (xw - x) / 2}" y="{top + 17}" font-size="13" font-weight="bold" text-anchor="middle">{q} УЗО</text><text x="{x + (xw - x) / 2}" y="{top + 33}" font-size="11.5" text-anchor="middle">40 А · 30 мА</text>'
        s += f'<path d="M{x} {top + 52}H{xw}" stroke="{c}" stroke-width="2"/><path d="M{x + (xw - x) / 2} {top + 40}V{top + 52}" stroke="{c}" stroke-width="2"/>'
        for i, (qf, r, name) in enumerate(groups):
            xx = x + i * 34; s += f'<path d="M{xx} {top + 52}V{top + 62}" stroke="{c}" stroke-width="2"/>' + brk(xx, top + 62, '', col=c)
            s += f'<path d="M{xx} {top + 124}V{top + 140}" stroke="{c}" stroke-width="2"/><path d="M{xx - 6} {top + 140}L{xx} {top + 152}L{xx + 6} {top + 140}Z" fill="{c}"/>'
            s += f'<text x="{xx - 4}" y="{top + 164}" font-size="12.5" font-weight="bold" transform="rotate(90 {xx - 4} {top + 164})">{esc(qf)} {esc(r)} · {esc(name)}</text>'
        return s, xw
    for q, ph, groups in RCD[:4]:
        s, xw = rcd_block(x, top1, q, ph, groups); b += s; x = xw + 62
    # второй ярус — свои шины (продолжение), без длинных вертикалей через подписи первого яруса
    y2 = top1 + 470; ys2 = {k: y2 + i * 16 for i, k in enumerate(['A', 'B', 'C', 'N', 'PE'])}
    for k, yv in ys2.items():
        c = PH.get(k, '#1565c0' if k == 'N' else '#2e7d32')
        b += f'<path d="M{x0 + 20} {yv}H{xe}" stroke="{c}" stroke-width="{3 if k in PH else 2.5}"{" stroke-dasharray=\"10 5\"" if k == "PE" else ""}/><text x="{x0 - 30}" y="{yv + 5}" font-size="14" font-weight="bold" fill="{c}">{ {"A": "L1 (A)", "B": "L2 (B)", "C": "L3 (C)"}.get(k, k) }</text>'
    b += f'<text x="{xe}" y="{y2 - 10}" font-size="13" font-style="italic" text-anchor="end" fill="#555">шины L1/L2/L3/N/PE (продолжение — те же шины щита)</text>'
    top2 = ys2['PE'] + 40; x = x0 + 70
    for q, ph, groups in RCD[4:]:
        s, xw = rcd_block(x, top2, q, ph, groups, ys2); b += s; x = xw + 62
    x += 10
    for qf, r, ph, name, _ in LIGHT:
        b += column(x, top2, ph, qf, r, name, ys=ys2); x += 36
    note, _ = notes_box(1330, top1 + 40, 1010, 'Примечания', [
        'Номиналы автоматов и УЗО на фото не читаются, поэтому на схеме указаны типовые значения: C10 для освещения, C16 для розеток, C20–C25 для мощного оборудования. Перед сдачей необходимо сверить номиналы с маркировкой на установленных аппаратах и при расхождении исправить схему.',
        'Назначение групп с пометкой «уточнить» определено предположительно, по составу оборудования кафе. Необходимо проверить фактическое назначение прозвонкой и подписать группы на маркировке щита.',
        'Фазы распределены равномерно по количеству групп (секции УЗО по очереди L1, L2, L3), без учёта фактической мощности. После запуска рекомендуется замерить токи по фазам и при перекосе более 15–20 % перенести часть групп на менее нагруженную фазу.',
        'На одно УЗО 30 мА рекомендуется подключать не более 4–6 групп. Кофемашину и холодильное оборудование желательно подключать к отдельным УЗО, чтобы ложное срабатывание не отключало всю секцию.',
        'Реле контроля напряжения KV1 должно отключать нагрузку при перекосе или обрыве фазы. Необходимо проверить уставки и задержку повторного включения: для компрессорного оборудования она должна быть не менее 3 минут.',
        'Люстры, трек Flarity, вывеска, гирлянда, подвесы над столами, бра, подсветка ступеней, неон, свет санузла и кладовой включаются через реле WB-MR6C (листы 2б и 3). Диммируются только светодиодные ленты — через диммеры WB-LED.'])
    b += note
    return svg(b, 'Лист 1. Однолинейная схема щита', 'Ввод 3ф → QF1 → реле контроля напряжения KV1 → шины L1/L2/L3/N/PE → отходящие линии', 1)

# ---------- лист 2: расположение в щите ----------
def sheet2():
    b = ''; M = 30   # ширина модуля, px
    def mod(x, y, n, kind, tag, sub=''):
        w = n * M; h = 84
        fill = {'qf': '#f7f7f7', 'rcd': '#f7f7f7', 'wb': '#ffffff', 'psu': '#1e88e5', 'blk': '#1565c0', 'term': '#e0e0e0', 'pe': '#c5e1a5', 'kv': '#ffffff', 'ups': '#ffffff', 'arl': '#f5f5f5'}[kind]
        s = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="3" fill="{fill}" stroke="#555" stroke-width="1.2"/>'
        if kind in ('qf', 'rcd'):
            for i in range(n): s += f'<rect x="{x + i * M + 6}" y="{y + 52}" width="{M - 12}" height="20" fill="#1565c0"/>'
            if kind == 'rcd': s += f'<rect x="{x + w - 22}" y="{y + 30}" width="12" height="12" fill="#ff9800"/>'
        if kind == 'wb': s += f'<circle cx="{x + 14}" cy="{y + 34}" r="7" fill="#7cb342"/><rect x="{x + 3}" y="{y + 4}" width="{w - 6}" height="14" fill="#43a047"/><rect x="{x + 3}" y="{y + h - 18}" width="{w - 6}" height="14" fill="#43a047"/>'
        if kind == 'psu': s += f'<text x="{x + w / 2}" y="{y + 60}" font-size="13" font-weight="bold" fill="#fff" text-anchor="middle">MW</text>'
        tw_ = min(50, w - 2); s += f'<rect x="{x + w / 2 - tw_ / 2}" y="{y - 20}" width="{tw_}" height="17" fill="#ffeb3b" stroke="#c9a800"/><text x="{x + w / 2}" y="{y - 7}" font-size="{12 if w >= 50 else 9.5}" font-weight="bold" text-anchor="middle">{esc(tag)}</text>'
        if sub: s += f'<text x="{x + w / 2}" y="{y + 40}" font-size="11" text-anchor="middle" font-weight="bold" fill="{"#fff" if kind in ("psu", "blk") else "#222"}">{esc(sub)}</text>'
        return s, w
    rails = [
        ('Рейка 1', [('pe', 14, 'PE', 'шина PE'), ('pe', 14, 'PE', 'шина PE')]),
        ('Рейка 2', [('term', 3, 'X24', '24 В пред.'), ('term', 16, 'X1', 'клеммы N / цепи'), ('blk', 4, 'N1', 'N')]),
        ('Рейка 3', [('psu', 6, 'U1', 'NDR-480-24'), ('psu', 6, 'U2', 'NDR-480-24'), ('psu', 6, 'U3', 'NDR-480-24'), ('term', 3, 'X2', '24 В')]),
        ('Рейка 4', [('wb', 3, f'D{i}', 'WB-LED') for i in range(1, 7)] + [('wb', 3, f'R{i}', 'WB-MR6C v.2') for i in range(1, 5)]),
        ('Рейка 5', [('arl', 4, 'U4', 'БП 24 В'), ('ups', 3, 'UPS', 'WB-UPS v.2'), ('wb', 9, 'WB7', 'Wiren Board 7'), ('term', 1, 'X3', ''), ('wb', 3, 'M1', 'WB-MCM8'), ('wb', 3, 'R5', 'WB-MR6C v.2')]),
        ('Рейка 6', [('qf', 4, 'QF1', '4P C63'), ('kv', 5, 'KV1', 'РКН 3ф'), ('blk', 3, 'XN', 'N'), ('blk', 3, 'XN', 'N')]),
        ('Рейка 7', [('qf', 3, q[0], q[2] + ' 3P') for q in G3[:5]] + [('blk', 3, 'L1', 'L1'), ('blk', 3, 'L2', 'L2'), ('blk', 3, 'L3', 'L3')]),
        ('Рейка 8', [('qf', 3, q[0], q[2] + ' 3P') for q in G3[5:]] + [('qf', 1, g[0], g[1]) for g in G1] + sum([[('rcd', 2, q, 'УЗО')] + [('qf', 1, g[0], g[1]) for g in gs] for q, _, gs in RCD[:2]], [])),
        ('Рейка 9', sum([[('rcd', 2, q, 'УЗО')] + [('qf', 1, g[0], g[1]) for g in gs] for q, _, gs in RCD[2:6]], [])),
        ('Рейка 10', sum([[('rcd', 2, q, 'УЗО')] + [('qf', 1, g[0], g[1]) for g in gs] for q, _, gs in RCD[6:]], []) + [('blk', 3, 'XN', 'N')]),
        ('Рейка 11', [('qf', 1, g[0], g[1]) for g in LIGHT]),
        ('Рейка 12', [('blk', 4, f'N{i}', 'N') for i in range(2, 6)] + [('term', 8, 'XN', 'шина N')]),
        ('Рейка 13', [('pe', 3, 'PE', 'PE'), ('term', 8, 'XPE', 'шина PE')]),
    ]
    x0, y = 190, 165; rh = 100; gap = 8
    # двери шкафа — рамка
    b += f'<rect x="{x0 - 40}" y="{y - 40}" width="{36 * M + 80}" height="{len(rails) * (rh + 6) + 30}" fill="none" stroke="#111" stroke-width="10" rx="6"/>'
    for name, mods in rails:
        b += f'<rect x="{x0 - 20}" y="{y + 32}" width="{36 * M + 40}" height="20" fill="#cfd8dc" stroke="#90a4ae"/><text x="{x0 - 56}" y="{y + 47}" font-size="13" text-anchor="end" fill="#555">{esc(name)}</text>'
        x = x0; sc = 0.8
        for kind, n, tag, sub in mods:
            s, w = mod(x, y + 0, n, kind, tag, sub); b += s; x += w + 2
        y += rh + 6
    note, yy = notes_box(36 * M + 260, 170, 2400 - (36 * M + 260) - 80, 'Обратить внимание', [
        'Расположение — как на фото (13 реек, сверху вниз). Обозначения QF/УЗО — по порядку слева направо; на фото маркировка не читается — сверить с бирками.',
        'Рейка 3: три БП Mean Well NDR-480-24 (по 480 Вт) питают диммеры лент WB-LED. Нагрузка на БП ≤ 80 % (≈ 384 Вт); пусковой ток NDR-480 — каждому БП свой автомат C10 (QF10–QF12), не объединять выходы БП.',
        'Рейка 4–5: модули Wiren Board на общей шине RS-485 (A/B/GND) и питании 24 В от U4 через WB-UPS v.2 — силовые 24 В лент (U1–U3) с питанием модулей не смешивать.',
        'Между рейками 4 и 5 — витая пара RS-485 шлейфом; провода 230 В реле (K1–K6) и 24 В лент развести по разным сторонам рейки, не в одном жгуте с RS-485.',
        'Рейки 8–10: УЗО с оранжевой кнопкой «Тест» — 9 секций; после УЗО N групп — только с N своей секции (иначе ложные срабатывания).',
        'Рейки 12–13: шины N и PE — проверить, что N разных УЗО не объединены после аппаратов.'])
    b += note
    return svg(b, 'Лист 2. Расположение аппаратов в щите', 'Вид спереди, рейки DIN, маркировка по фото (жёлтые бирки)', 2)

# ---------- лист 3: автоматизация Wiren Board ----------
def sheet3():
    b = ''
    def box(x, y, w, h, title, sub='', fill='#fff', stroke='#333', tc='#111'):
        s = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{fill}" stroke="{stroke}" stroke-width="1.8"/><text x="{x + w / 2}" y="{y + 24}" font-size="15" font-weight="bold" text-anchor="middle" fill="{tc}">{esc(title)}</text>'
        for i, l in enumerate(sub.split('\n') if sub else []): s += f'<text x="{x + w / 2}" y="{y + 44 + i * 17}" font-size="12.5" text-anchor="middle" fill="{tc}">{esc(l)}</text>'
        return s
    def line(pts, col, w=2.6, dash=False):
        return f'<path d="M' + 'L'.join(f'{x} {y}' for x, y in pts) + f'" fill="none" stroke="{col}" stroke-width="{w}"{" stroke-dasharray=\"8 5\"" if dash else ""}/>'
    # контроллер
    b += box(110, 170, 300, 120, 'Wiren Board 7', 'контроллер, модуль Zigbee\nSprut.Hub: интерфейс, сценарии,\nуведомления', '#f1f8e9', '#558b2f')
    b += box(110, 330, 300, 70, 'Планшет персонала / смартфон', 'веб-интерфейс Sprut.Hub (Wi-Fi / LAN)', '#fff', '#777')
    b += line([(260, 290), (260, 330)], '#607d8b', 2.4, True)
    b += box(110, 440, 300, 90, 'Термостаты Lytko 101', 'подогрев подоконников\nZigbee (без проводов к WB7)', '#fff3e0', '#ef6c00')
    b += f'<text x="420" y="480" font-size="13" font-weight="bold" fill="#ef6c00">)))  Zigbee</text>'
    b += box(110, 570, 300, 90, 'Питание 24 В автоматики', 'U4 — БП 24 В → WB-UPS v.2\n→ V+ / GND всех модулей', '#ffebee', '#c62828')
    # шина RS-485-1: модули
    xs = 470; yb = 220
    b += line([(410, yb), (2300, yb)], '#e0b000', 3.2); b += line([(410, yb + 10), (2300, yb + 10)], '#8d8d8d', 3.2)
    b += f'<text x="430" y="{yb - 10}" font-size="14" font-weight="bold">RS-485-1 (A — жёлтый, B — серый), Modbus RTU, шлейфом</text>'
    mods = [('R1', 'WB-MR6C v.2'), ('R2', 'WB-MR6C v.2'), ('R3', 'WB-MR6C v.2'), ('R4', 'WB-MR6C v.2 (резерв)'), ('M1', 'WB-MCM8')] + [(f'D{i}', 'WB-LED') for i in range(1, 7)]
    step = 150
    for i, (t, m) in enumerate(mods):
        x = xs + i * step
        b += f'<circle cx="{x + 50}" cy="{yb}" r="4" fill="#e0b000"/><circle cx="{x + 60}" cy="{yb + 10}" r="4" fill="#8d8d8d"/>'
        b += line([(x + 50, yb), (x + 50, yb + 60)], '#e0b000', 2.2) + line([(x + 60, yb + 10), (x + 60, yb + 60)], '#8d8d8d', 2.2)
        b += box(x, yb + 60, 120, 70, t, m, '#fff', '#43a047')
    b += f'<text x="{xs + len(mods) * step - 30}" y="{yb + 40}" font-size="12.5" font-weight="bold" fill="#c62828">120 Ом на конце</text>'
    # реле → нагрузки
    loads = [('R1.K1', 'Люстра, малый зал', 'MOD058PL-L65BS3K Rim, 81 Вт'), ('R1.K2', 'Люстра, большой зал', 'MOD058PL-L100BK Rim, 107 Вт'), ('R1.K3', 'Люстра у входа', 'MOD210PL-L39BS3K Cosmo, 39 Вт'),
             ('R1.K4', 'Люстра-трек над стойкой', 'Flarity 24 В: реле на входе 230 В его БП'), ('R1.K5', 'Вывеска на входе', ''), ('R1.K6', 'Гирлянда', ''),
             ('R2.K1', 'Подвесы над столами, гр. 1', 'Mound (Freya)'), ('R2.K2', 'Подвесы над столами, гр. 2', 'Mound (Freya)'), ('R2.K3', 'Подвесы над столами, гр. 3', 'Mound (Freya)'),
             ('R2.K4', 'Бра, переход', ''), ('R2.K5', 'Бра, колонны', ''), ('R2.K6', 'Подсветка ступеней', ''),
             ('R3.K1', 'Неон за панелью', ''), ('R3.K2', 'Зеркало, с/у', ''), ('R3.K3', 'Свет, с/у', ''), ('R3.K4', 'Свет, кладовая', ''), ('R3.K5–K6', 'Резерв', ''), ('R4', 'Резерв (6 каналов)', '')]
    yl = 430
    b += f'<text x="{xs}" y="{yl - 20}" font-size="17" font-weight="bold">Реле WB-MR6C → свет 230 В (вкл/выкл)</text>'
    for i, (k, n, s_) in enumerate(loads):
        y = yl + i * 31
        b += f'<rect x="{xs}" y="{y}" width="92" height="26" fill="#fff" stroke="#43a047"/><text x="{xs + 46}" y="{y + 18}" font-size="13" font-weight="bold" text-anchor="middle">{esc(k)}</text>'
        b += line([(xs + 92, y + 13), (xs + 130, y + 13)], '#e53935', 2.4)
        b += f'<text x="{xs + 138}" y="{y + 18}" font-size="14" font-weight="bold">{esc(n)}</text>' + (f'<text x="{xs + 138 + len(n) * 8.2 + 10}" y="{y + 18}" font-size="12.5" fill="#444">{esc(s_)}</text>' if s_ else '')
    b += f'<text x="{xs}" y="{yl + len(loads) * 31 + 10}" font-size="12.5" fill="#444">K1–K3 — общий COM1, K4–K6 — общий COM2: один автомат на тройку каналов (лист 2б)</text>'
    # WB-LED → ленты MIX
    zones = ['Стойки', 'Окна', 'Стойки 2', 'Бар низ', 'Бар верх', 'Плинтус бар', 'Плинтус зал']
    leds = [('D1', zones[0:2]), ('D2', zones[2:4]), ('D3', zones[4:6]), ('D4', zones[6:7]), ('D5', ['продолжение длинных участков — уточнить']), ('D6', ['резерв / продолжение — уточнить'])]
    xl = 1000
    b += f'<text x="{xl}" y="{yl - 20}" font-size="17" font-weight="bold">WB-LED → ленты MIX 24 В</text>'
    for i, (d, zs) in enumerate(leds):
        y = yl + i * 62
        b += f'<rect x="{xl}" y="{y}" width="70" height="46" fill="#fff" stroke="#43a047"/><text x="{xl + 35}" y="{y + 28}" font-size="14" font-weight="bold" text-anchor="middle">{d}</text>'
        for j, z in enumerate(zs):
            yy = y + 12 + j * 22
            b += line([(xl + 70, yy), (xl + 130, yy)], '#ff9800', 2.4) + line([(xl + 70, yy + 6), (xl + 130, yy + 6)], '#4fc3f7', 2.4)
            b += f'<text x="{xl + 140}" y="{yy + 7}" font-size="13.5" font-weight="bold">{esc(("кан. " + ("1–2" if j == 0 else "3–4") + ": ") if len(zs) > 1 or "уточнить" not in z else "")}{esc(z)}</text>'
    b += f'<text x="{xl}" y="{yl + 6 * 62 + 4}" font-size="12.5" fill="#444">оранжевый — WW (тёплый), голубой — CW (холодный);</text><text x="{xl}" y="{yl + 6 * 62 + 20}" font-size="12.5" fill="#444">общий «+24 В» ленты — с клеммы «+» WB-LED</text>'
    b += box(xl, yl + 6 * 62 + 36, 430, 64, 'U1–U3: Mean Well NDR-480-24', 'U1 → D1, D2;   U2 → D3, D4;   U3 → D5, D6', '#e3f2fd', '#1e88e5')
    # WB-MCM8 → выключатели
    xm = 1560
    b += f'<text x="{xm}" y="{yl - 20}" font-size="17" font-weight="bold">WB-MCM8 → выключатели</text>'
    ins = [('IN1', 'Кухня — выключатель 1'), ('IN2', 'Кухня — выключатель 2'), ('IN3', 'Бар — выключатель 1'), ('IN4', 'Подсветка бара, группа 1: бар + вход (проходные, параллельно)'),
           ('IN5', 'Подсветка бара, группа 2: бар + вход (проходные, параллельно)'), ('IN6', 'Вход — выключатель 1'), ('IN7', 'Вход — выключатель 2'), ('IN8', 'резерв')]
    for i, (k, n) in enumerate(ins):
        y = yl + i * 46
        b += f'<rect x="{xm}" y="{y}" width="64" height="32" fill="#fff" stroke="#43a047"/><text x="{xm + 32}" y="{y + 21}" font-size="13" font-weight="bold" text-anchor="middle">{k}</text>'
        b += line([(xm + 64, y + 16), (xm + 110, y + 16)], '#ff8c00', 2.2)
        b += f'<text x="{xm + 118}" y="{y + 21}" font-size="13.5"{" font-weight=\"bold\"" if "параллельно" in n else ""}>{esc(n)}</text>'
    b += f'<text x="{xm}" y="{yl + 8 * 46 + 6}" font-size="12.5" fill="#444">2 на кухне + 3 на баре + 4 у входа = 9 клавиш; две пары проходных</text><text x="{xm}" y="{yl + 8 * 46 + 22}" font-size="12.5" fill="#444">(бар/вход) — параллельно на один вход → 7 входов + 1 резерв</text>'
    # RS-485-2: датчики
    yd = 1140
    b += line([(410, yd), (1500, yd)], '#e0b000', 3.2) + line([(410, yd + 10), (1500, yd + 10)], '#8d8d8d', 3.2) + line([(410, 210), (410, yd)], '#e0b000', 2.2)
    b += f'<text x="430" y="{yd - 10}" font-size="14" font-weight="bold">RS-485-2: датчики в зале (отдельная линия от щита)</text>'
    for i in range(8):
        x = 470 + i * 128
        b += f'<circle cx="{x + 40}" cy="{yd}" r="4" fill="#e0b000"/>' + line([(x + 40, yd), (x + 40, yd + 40)], '#e0b000', 2) + line([(x + 50, yd + 10), (x + 50, yd + 40)], '#8d8d8d', 2)
        b += box(x, yd + 40, 112, 66, f'WB-MSW №{i + 1}', 'v.4: T, RH, CO₂', '#fff', '#43a047')
    b += f'<text x="470" y="{yd + 136}" font-size="13" fill="#444">Показания датчиков — в Sprut.Hub; вентиляцией и кондиционированием управляет персонал (вручную по показаниям).</text>'
    note, _ = notes_box(1560, 960, 780, 'Примечания', [
        'Шину RS-485 вести только шлейфом, без ответвлений «звездой», экранированной витой парой с общим проводом GND. На последнем модуле каждой линии установить терминатор 120 Ом. Датчики WB-MSW вынесены на вторую линию RS-485, чтобы длинная линия по залу не влияла на работу модулей в щите.',
        'Каждому модулю назначить свой адрес Modbus. Адреса рекомендуется записать в таблицу на дверце щита (R1–R4, M1, D1–D6, датчики 1–8).',
        'Реле WB-MR6C коммутируют светильники с LED-драйверами, у которых большой пусковой ток. Рекомендуется подключать к одному каналу не более 1–2 люстр, а для гирлянды, вывески и неона проверить мощность и пусковой ток по паспорту.',
        'Трек Flarity работает от 24 В, поэтому реле должно коммутировать 230 В на входе его блока питания, а не выход 24 В.',
        'На входы WB-MCM8 подключать только сухие контакты (звонковые клавиши); подавать на них 230 В нельзя. Проходные пары бара и входа подключить параллельно на один вход, а логику «переключить» настроить в Sprut.Hub.',
        'Ленту MIX подключать к двум каналам WB-LED на зону (тёплый и холодный белый). Длинные участки рекомендуется питать с двух концов; ток канала не должен превышать паспортный, а длинную зону следует разделить на два модуля (D5, D6).',
        'Термостаты Lytko 101 работают по Zigbee. Необходимо проверить уровень сигнала до каждого термостата и при слабом сигнале установить в зале Zigbee-ретранслятор (например, умную розетку-роутер).'])
    b += note
    return svg(b, 'Лист 3. Автоматизация на Wiren Board', 'WB7 + Sprut.Hub, RS-485, реле → свет 230 В, WB-LED → ленты MIX, WB-MCM8 → выключатели, датчики WB-MSW, Zigbee', 4)

# ---------- лист 4: таблица групп ----------
def sheet4():
    b = ''; rows = []
    rows.append(('—', 'QF1', '4P C63', '', 'Вводной автомат', ''))
    rows.append(('—', 'KV1', '3ф', '', 'Реле контроля напряжения', 'проверить уставки'))
    for qf, p, r, ph, name, note in G3: rows.append(('ABC', qf, r + ' 3P', '', name, note))
    for qf, r, ph, name in G1: rows.append((ph, qf, r, '', name, ''))
    for q, ph, gs in RCD:
        for qf, r, name in gs: rows.append((ph, qf, r, q + ' 40А 30мА', name, 'уточнить' if 'Резерв' not in name and qf not in ('QF13', 'QF15', 'QF17', 'QF21') else ''))
    for qf, r, ph, name, note in LIGHT: rows.append((ph, qf, r, '', name, note))
    cols = [('Фаза', 70), ('Аппарат', 90), ('Номинал', 100), ('УЗО', 130), ('Назначение', 360), ('Проверить / примечание', 280)]
    half = (len(rows) + 1) // 2
    for part, (x0, chunk) in enumerate([(70, rows[:half]), (70 + sum(c[1] for c in cols) + 50, rows[half:])]):
        y = 170; x = x0
        for name, w in cols:
            b += f'<rect x="{x}" y="{y}" width="{w}" height="34" fill="#424242" stroke="#222"/><text x="{x + 8}" y="{y + 22}" font-size="14" font-weight="bold" fill="#fff">{esc(name)}</text>'; x += w
        y += 34
        for r in chunk:
            ph = r[0]; fill = PHF.get(ph, '#eeeeee' if ph in ('ABC', '—') else '#fff')
            x = x0
            for (name, w), v in zip(cols, r):
                b += f'<rect x="{x}" y="{y}" width="{w}" height="31" fill="{fill}" stroke="#9e9e9e"/><text x="{x + 8}" y="{y + 21}" font-size="13.5"{" font-weight=\"bold\"" if name in ("Фаза", "Аппарат") else ""}>{esc(v)}</text>'; x += w
            y += 31
    # баланс фаз (по числу групп)
    cnt = {p: sum(1 for r in rows if r[0] == p) for p in 'ABC'}
    b += f'<text x="70" y="{H - 150}" font-size="15" font-weight="bold">Однофазных групп по фазам: A — {cnt["A"]}, B — {cnt["B"]}, C — {cnt["C"]} (по количеству, не по мощности). Номиналы — типовые, по фото не читаются; «уточнить» — назначение предположено.</text>'
    return svg(b, 'Лист 4. Таблица групп', 'Фаза, аппарат, номинал, УЗО, назначение — восстановлено по фото', 5)

if __name__ == '__main__':
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else OUT
    for name, f in [('1', sheet1), ('3', sheet3), ('4', sheet4)]:   # лист 2 заменён монтажными 2а/2б (cafe_wiring.py)
        open(os.path.join(out, f'cafe-{name}.svg'), 'w', encoding='utf-8').write(f())
    print('ok')
