#!/usr/bin/env python3
"""Щит кафе — монтажные листы 2а (силовая часть) и 2б (автоматика) в стиле заказчика (ЩИТ_Дом):
настоящие фигуры аппаратов из его библиотек Visio (vendor/visio-figs, конвертированы из .vss),
провода в цветах фаз заводятся в винты клемм, наконечники НШВИ + маркеры, гребёнки, отходящие линии вниз.
python3 tools/projects/cafe_wiring.py out_dir   →  cafe-2a.svg, cafe-2b.svg"""
import html, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'vsdx'))
import cafe_shield as CS
from screws import circles, vbox

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
FIGDIR = os.path.join(ROOT, 'vendor', 'visio-figs')
esc = lambda s: html.escape(str(s))
FONT = "Arial, 'DejaVu Sans', sans-serif"
W, H = 4300, 3040
PT = 0.667                    # px на 1 pt фигуры (фигуры Visio в натуральную величину: 1 мм = 2,835 pt) → модуль 18 мм ≈ 34 px
WC = {'A': '#8a8a8a', 'B': '#e53935', 'C': '#212121', 'N': '#1e88e5', 'PE': '#43a047', '24': '#d32f2f', '0V': '#212121', 'RA': '#f9a825', 'RB': '#9e9e9e', 'SIG': '#7b1fa2'}
PHN = {'A': 'L1', 'B': 'L2', 'C': 'L3'}

# ---------------- библиотека фигур ----------------
_SYM = {}      # id → (symbol svg, viewBox crop)
def fig(file, crop=None, repl=None, tint=None):
    """фигура как <symbol>; crop=(x0, w) в долях ширины — обрезать выступающий текст; repl — замены текста (номинал)."""
    key = (file, crop, tuple(sorted((repl or {}).items())), tuple(sorted((tint or {}).items())))
    sid = 'f%d' % (abs(hash(key)) % 10 ** 8)
    if sid not in _SYM:
        s = open(os.path.join(FIGDIR, file), encoding='utf-8').read()
        vb = vbox(s)
        for a, b in (repl or {}).items():
            s = re.sub(r'>(\s*)' + re.escape(a) + r'(\s*)</tspan>', lambda m: '>' + m.group(1) + b + m.group(2) + '</tspan>', s)
        if tint:
            for a, b in tint.items(): s = s.replace(a, b)
        inner = s[s.index('>', s.index('<svg')) + 1: s.rindex('</svg>')]
        inner = re.sub(r'\sid="[^"]*"', '', inner)
        cv = list(vb)
        if crop: cv = [vb[0] + crop[0] * vb[2], vb[1], crop[1] * vb[2], vb[3]]
        _SYM[sid] = (f'<symbol id="{sid}" viewBox="{" ".join("%.2f" % v for v in cv)}" overflow="hidden">{inner}</symbol>', cv, vb, s)
    return sid

def screws_of(sid, r):
    _, cv, vb, s = _SYM[sid]
    pts = sorted([(x, y) for rr, x, y in circles(s) if abs(rr - r) < 0.15], key=lambda p: (round(p[1]), p[0]))
    return [((x - cv[0]) / cv[2], (y - cv[1]) / cv[3]) for x, y in pts if cv[0] - 1 <= x <= cv[0] + cv[2] + 1]

class Dev:
    """аппарат на рейке: фигура, позиция, клеммы {имя: (x, y, сторона)}"""
    def __init__(self, tag, sid, terms, note='', label=None):
        self.tag, self.sid, self.tnorm, self.note, self.label = tag, sid, terms, note, label
        cv = _SYM[sid][1]; self.w = cv[2] * PT; self.h = cv[3] * PT
    def place(self, x, y): self.x, self.y = x, y; return self
    def t(self, name):
        fx, fy, side = self.tnorm[name]
        return (self.x + fx * self.w, self.y + fy * self.h, side)
    def svg(self):
        s = f'<use href="#{self.sid}" x="{self.x:.1f}" y="{self.y:.1f}" width="{self.w:.1f}" height="{self.h:.1f}"/>'
        lab = self.label if self.label is not None else self.tag
        if lab:
            tw = max(len(lab) * 8.2 + 10, 30); tw = min(tw, max(self.w - 4, 30))
            cx = self.x + self.w / 2; yy = self.y + self.h * 0.60
            fs = 13 if len(lab) * 8.2 + 10 <= tw else max(9, 13 * tw / (len(lab) * 8.2 + 10))
            s += (f'<rect x="{cx - tw / 2:.1f}" y="{yy:.1f}" width="{tw:.1f}" height="19" rx="9" fill="#ffeb3b" stroke="#b59a00" stroke-width="1"/>'
                  f'<text x="{cx:.1f}" y="{yy + 14:.1f}" font-size="{fs:.1f}" font-weight="bold" text-anchor="middle">{esc(lab)}</text>')
        return s

def T(names_top, names_bot, pts_top, pts_bot):
    d = {}
    for n, (x, y) in zip(names_top, pts_top):
        if n: d[n] = (x, y, 'top')
    for n, (x, y) in zip(names_bot, pts_bot):
        if n: d[n] = (x, y, 'bot')
    return d

def mcb(tag, poles, rating, label=None):
    file = f's9_mcb{poles}.svg'; art = {1: 'S9F221', 2: 'S9F222', 3: 'S9F223', 4: 'S9F224'}[poles] + rating[1:].zfill(2)
    sid = fig(file, crop=(0, 0.536) if poles == 1 else None, repl={'C16': rating, f'S9F22{poles}16': art})
    sc = screws_of(sid, 12.8); top = [p for p in sc if p[1] < 0.5]; bot = [p for p in sc if p[1] > 0.5]
    names = ['1', '3', '5', '7'][:poles]
    return Dev(tag, sid, T(names, [str(int(n) + 1) for n in names], top, bot), label=label)

def mcb_main(tag):
    sid = fig('s9h_mcb4.svg'); sc = screws_of(sid, 12.8)
    return Dev(tag, sid, T(['1', '3', '5', 'N'], ['2', '4', '6', 'N\''], [p for p in sc if p[1] < .5], [p for p in sc if p[1] > .5]))

def rccb(tag, rating='40A'):
    sid = fig('s9_rccb2.svg', repl={'25A': rating, 'S9R22225': 'S9R222' + rating[:-1]})
    sc = screws_of(sid, 12.8)
    return Dev(tag, sid, T(['N', '1'], ['N\'', '2'], [p for p in sc if p[1] < .5], [p for p in sc if p[1] > .5]))

BLUE = {'#d9d9d9': '#90caf9', '#bfbfbf': '#64b5f6', '#a6a6a6': '#42a5f5', '#ffffff': '#e3f2fd'}
def dblock(tag, kind='L', label=None):
    """модульный распределительный блок EKF: вход (крупный винт) + 7 выходов"""
    if kind == 'N':
        sid = fig('ekf_blk_l.svg', tint=BLUE)
    else:
        sid = fig('ekf_blk_l.svg')
    d = {'IN': (0.30, 0.31, 'top'), 'o1': (0.747, 0.279, 'top'), 'o2': (0.253, 0.578, 'top'), 'o3': (0.5, 0.578, 'top'), 'o4': (0.747, 0.578, 'top'),
         'o5': (0.253, 0.722, 'bot'), 'o6': (0.5, 0.722, 'bot'), 'o7': (0.747, 0.722, 'bot')}
    return Dev(tag, sid, d, label=label)

def nbar(tag, label=None):
    """малый блок N (синий): вход сверху + 3 + 4 отвода"""
    sid = fig('ekf_blk_s.svg', tint=BLUE)
    d = {'IN': (0.22, 0.567, 'top'), 'i2': (0.5, 0.567, 'top'), 'i3': (0.77, 0.567, 'top'),
         'o1': (0.18, 0.737, 'bot'), 'o2': (0.39, 0.737, 'bot'), 'o3': (0.60, 0.737, 'bot'), 'o4': (0.81, 0.737, 'bot')}
    return Dev(tag, sid, d, label=label)

def kv1(tag):
    """реле контроля напряжения 3ф — фигуры в библиотеках нет (F&F CP-723 в запароленном архиве): рисуется своим блоком"""
    return Custom(tag, 4, 'РКН 3ф', ['L1', 'L2', 'L3', 'N'], ['11', '12', '14', ''])

class Custom(Dev):
    def __init__(self, tag, mods, title, top, bot):
        self.tag, self.note, self.label = tag, '', tag
        self.w = mods * 18 * 2.835 * PT; self.h = 85 * 2.835 * PT; self.title = title
        n = len(top); self.tnorm = {}
        for i, nm in enumerate(top):
            if nm: self.tnorm[nm] = ((i + 0.5) / n, 0.10, 'top')
        for i, nm in enumerate(bot):
            if nm: self.tnorm[nm] = ((i + 0.5) / len(bot), 0.90, 'bot')
        self.sid = None
    def svg(self):
        x, y, w, h = self.x, self.y, self.w, self.h
        s = f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="3" fill="#fafafa" stroke="#555" stroke-width="1.2"/>'
        s += f'<rect x="{x + 3:.1f}" y="{y + h * 0.2:.1f}" width="{w - 6:.1f}" height="{h * 0.6:.1f}" fill="#fff" stroke="#999"/>'
        for i in range(3): s += f'<rect x="{x + 8 + i * (w - 16) / 3:.1f}" y="{y + h * 0.27:.1f}" width="{(w - 16) / 3 - 4:.1f}" height="{h * 0.12:.1f}" fill="#263238"/>'
        for nm, (fx, fy, sd) in self.tnorm.items():
            cx, cy = x + fx * w, y + fy * h
            s += f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="7" fill="#e0e0e0" stroke="#666"/><path d="M{cx - 4:.1f} {cy - 4:.1f}L{cx + 4:.1f} {cy + 4:.1f}" stroke="#666" stroke-width="1.6"/>'
            s += f'<text x="{cx:.1f}" y="{cy + (17 if sd == "top" else -10):.1f}" font-size="9" text-anchor="middle">{esc(nm)}</text>'
        s += f'<text x="{x + w / 2:.1f}" y="{y + h * 0.5:.1f}" font-size="11" font-weight="bold" text-anchor="middle">{esc(self.title)}</text>'
        cx = x + w / 2; yy = y + h * 0.60
        s += f'<rect x="{cx - 24:.1f}" y="{yy:.1f}" width="48" height="19" rx="9" fill="#ffeb3b" stroke="#b59a00"/><text x="{cx:.1f}" y="{yy + 14:.1f}" font-size="13" font-weight="bold" text-anchor="middle">{esc(self.tag)}</text>'
        return s

# ---------------- провода ----------------
class Router:
    """провода по полосам между рейками и по вертикальным стволам слева/справа от реек"""
    def __init__(self, gaps, trunk_l, trunk_r):
        self.gaps = gaps          # список (y0, y1) промежутков: 0 — над первой рейкой, i — под рейкой i-1
        self.lanes = {}           # (gap, lane) → [(x0, x1)]
        self.tl, self.tr = trunk_l, trunk_r   # (x_from, step)
        self.trunks = {}          # (side, k) → [(y0, y1)]
        self.out = []
    def lane(self, g, x0, x1, pref=None):
        y0, y1 = self.gaps[g]; a, b = min(x0, x1) - 7, max(x0, x1) + 7
        top = y0 + (self.m_top if g > 0 else 20); bot = y1 - (self.m_bot if g < len(self.gaps) - 1 else 20)
        n = max(int((bot - top) / 6), 1)
        order = list(range(n))
        if pref == 'low': order = order[::-1]
        for k in order:
            if all(b < u or a > v for u, v in self.lanes.get((g, k), [])):
                self.lanes.setdefault((g, k), []).append((a, b)); return top + 3 + k * 6
        self.overflow = getattr(self, 'overflow', 0) + 1
        return (top + bot) / 2
    def trunk(self, side, ya, yb):
        a, b = min(ya, yb) - 6, max(ya, yb) + 6
        for k in range(60):
            if all(b < u or a > v for u, v in self.trunks.get((side, k), [])):
                self.trunks.setdefault((side, k), []).append((a, b))
                return (self.tl[0] - k * self.tl[1]) if side == 'L' else (self.tr[0] + k * self.tr[1])
        return self.tr[0]

def rpath(pts, r=7):
    """ломаная со скруглёнными углами"""
    p = [pts[0]]
    for q in pts[1:]:
        if abs(q[0] - p[-1][0]) > 0.01 or abs(q[1] - p[-1][1]) > 0.01: p.append(q)
    d = f'M{p[0][0]:.1f} {p[0][1]:.1f}'
    for i in range(1, len(p) - 1):
        (x0, y0), (x1, y1), (x2, y2) = p[i - 1], p[i], p[i + 1]
        l1 = max(abs(x1 - x0), abs(y1 - y0)); l2 = max(abs(x2 - x1), abs(y2 - y1)); rr = min(r, l1 / 2, l2 / 2)
        ax = x1 - (x1 - x0) / l1 * rr if l1 else x1; ay = y1 - (y1 - y0) / l1 * rr if l1 else y1
        bx = x1 + (x2 - x1) / l2 * rr if l2 else x1; by = y1 + (y2 - y1) / l2 * rr if l2 else y1
        d += f'L{ax:.1f} {ay:.1f}Q{x1:.1f} {y1:.1f} {bx:.1f} {by:.1f}'
    d += f'L{p[-1][0]:.1f} {p[-1][1]:.1f}'
    return d

def ferrule(x, y, side, col, mark, mlen=24):
    """наконечник НШВИ у винта + маркер (жёлтая трубка с надписью) — как на листах заказчика"""
    sg = -1 if side == 'top' else 1
    y1 = y + sg * 4; y2 = y + sg * 15
    s = f'<rect x="{x - 3.2:.1f}" y="{min(y1, y2):.1f}" width="6.4" height="11" fill="#c0c0c0" stroke="#555" stroke-width=".6"/>'
    y3 = y + sg * 15; y4 = y + sg * 25
    s += f'<rect x="{x - 4.6:.1f}" y="{min(y3, y4):.1f}" width="9.2" height="10" rx="1.5" fill="#222"/>'
    if mark:
        y5 = y + sg * 25; y6 = y + sg * (25 + mlen)
        cy = (y5 + y6) / 2
        s += (f'<rect x="{x - 6:.1f}" y="{min(y5, y6):.1f}" width="12" height="{mlen}" rx="2" fill="#ffeb3b" stroke="#b59a00" stroke-width=".7"/>'
              f'<text x="{x + 3.6:.1f}" y="{cy:.1f}" font-size="9" font-weight="bold" text-anchor="middle" transform="rotate(-90 {x + 3.6:.1f} {cy:.1f})">{esc(mark)}</text>')
    return s

class Sheet:
    def __init__(self):
        self.devs, self.wires, self.extra, self.stubs = [], [], '', []
    def wire(self, a, b, col, ma='', mb='', width=3.4, via=None):
        self.wires.append((a, b, col, ma, mb, width, via))
    def stub(self, a, col, mark, text='', length=4):
        self.stubs.append((a, col, mark, text, length))

def render_wires(sh, router, rail_of_y):
    s_w, s_f = '', ''
    for a, b, col, ma, mb, width, via in sh.wires:
        ax, ay, asd = a; bx, by, bsd = b
        ga = rail_of_y(ay, asd); gb = rail_of_y(by, bsd)
        ea = ay + (-27 - 26 if asd == 'top' else 27 + 26) if ma else ay + (-27 if asd == 'top' else 27)
        eb = by + (-27 - 26 if bsd == 'top' else 27 + 26) if mb else by + (-27 if bsd == 'top' else 27)
        slot = router.slot_for(ga, gb, ax, bx) if abs(ga - gb) == 1 else None
        if ga == gb:
            ly = router.lane(ga, ax, bx)
            pts = [(ax, ay), (ax, ly), (bx, ly), (bx, by)]
        elif slot is not None:
            la = router.lane(ga, ax, slot); lb = router.lane(gb, bx, slot)
            pts = [(ax, ay), (ax, la), (slot, la), (slot, lb), (bx, lb), (bx, by)]
        else:
            side = via or ('R' if (ax + bx) / 2 > router.mid else 'L')
            la = router.lane(ga, ax, router.tr[0] if side == 'R' else router.tl[0])
            lb = router.lane(gb, bx, router.tr[0] if side == 'R' else router.tl[0])
            tx = router.trunk(side, la, lb)
            router.lanes  # (полосы уже заняты до ствола)
            pts = [(ax, ay), (ax, la), (tx, la), (tx, lb), (bx, lb), (bx, by)]
        d = rpath(pts)
        s_w += f'<path d="{d}" fill="none" stroke="#000" stroke-opacity=".35" stroke-width="{width + 1.6}" stroke-linejoin="round"/><path d="{d}" fill="none" stroke="{col}" stroke-width="{width}" stroke-linejoin="round"/>'
        s_f += ferrule(ax, ay, asd, col, ma) + ferrule(bx, by, bsd, col, mb)
    for a, col, mark, text, length in sh.stubs:
        x, y, sd = a; sg = -1 if sd == 'top' else 1
        y2 = y + sg * (25 + 24 + length)
        s_w += f'<path d="M{x:.1f} {y:.1f}V{y2:.1f}" stroke="#000" stroke-opacity=".35" stroke-width="5"/><path d="M{x:.1f} {y:.1f}V{y2:.1f}" stroke="{col}" stroke-width="3.4"/>'
        s_w += f'<path d="M{x - 4:.1f} {y2:.1f}L{x:.1f} {y2 + sg * 7:.1f}L{x + 4:.1f} {y2:.1f}Z" fill="{col}"/>'
        s_f += ferrule(x, y, sd, col, mark)
        if text:
            ty = y2 + sg * 14
            s_f += f'<text x="{x + 3:.1f}" y="{ty:.1f}" font-size="9.5" fill="#333" transform="rotate(90 {x + 3:.1f} {ty:.1f})">{esc(text)}</text>'
    return s_w, s_f

def comb(devs, pole_names, phases=None):
    """гребёнчатая шина по верхним винтам группы аппаратов"""
    pts = []
    for d in devs:
        for n in pole_names(d): pts.append(d.t(n))
    if len(pts) < 2: return ''
    x0, x1 = pts[0][0] - 8, pts[-1][0] + 8; y = pts[0][1]
    s = f'<rect x="{x0:.1f}" y="{y - 21:.1f}" width="{x1 - x0:.1f}" height="9" rx="2" fill="#ffcc80" stroke="#8d6e63" stroke-width="1"/>'
    for i, (x, yy, _) in enumerate(pts):
        c = WC[phases[i % len(phases)]] if phases else '#8d6e63'
        s += f'<rect x="{x - 3:.1f}" y="{y - 13:.1f}" width="6" height="13" fill="{c}" stroke="#5d4037" stroke-width=".6"/>'
    return s

def frame(body, title, sub, sheet_no, total, defs):
    stamp_x, stamp_y = W - 760, H - 230
    rows = [('Объект:', 'Кафе — щит освещения и силовой'), (f'Часть {sheet_no}.', title), ('Город:', ''), ('Клиент:', ''), ('Подготовил:', 'Иванов Сергей'), ('Должность:', 'Инженер'), ('Контакты:', '')]
    stamp = f'<rect x="{stamp_x}" y="{stamp_y}" width="720" height="196" fill="#eeeeee" stroke="#9e9e9e"/>' + ''.join(
        f'<text x="{stamp_x + 16}" y="{stamp_y + 30 + i * 24}" font-size="16" font-weight="bold" fill="#8b1a1a">{k}</text><text x="{stamp_x + 150}" y="{stamp_y + 30 + i * 24}" font-size="16" font-style="italic">{esc(v)}</text>'
        for i, (k, v) in enumerate(rows)) + f'<text x="{W - 52}" y="{H - 44}" font-size="13" text-anchor="end" fill="#777">Лист {sheet_no} из {total}</text>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}"><defs>{defs}</defs>'
            f'<rect width="{W}" height="{H}" fill="#fff"/><rect x="24" y="24" width="{W - 48}" height="{H - 48}" fill="none" stroke="#333" stroke-width="2.5"/>'
            f'<text x="70" y="88" font-size="38" font-weight="bold">{esc(title)}</text><text x="70" y="124" font-size="20" fill="#555">{esc(sub)}</text>{body}{stamp}</svg>')

def rack(x0, x1, y0, y1, rails_y):
    """открытая стойка (как на фото): чёрные стойки с перфорацией + DIN-рейки"""
    s = ''
    for x in (x0, x1 - 46):
        s += f'<rect x="{x}" y="{y0}" width="46" height="{y1 - y0}" rx="8" fill="#212121"/>'
        for yy in range(int(y0) + 30, int(y1) - 20, 34): s += f'<rect x="{x + 17}" y="{yy}" width="12" height="16" rx="3" fill="#616161"/>'
    for ry in rails_y:
        s += f'<rect x="{x0 + 30}" y="{ry - 17}" width="{x1 - x0 - 60}" height="34" fill="#cfd8dc" stroke="#90a4ae"/><rect x="{x0 + 30}" y="{ry - 8}" width="{x1 - x0 - 60}" height="16" fill="#b0bec5"/>'
        for xx in range(int(x0) + 60, int(x1) - 60, 40): s += f'<rect x="{xx}" y="{ry - 4}" width="18" height="8" rx="3" fill="#eceff1"/>'
    return s

def cable(rating, poles):
    mm = {'C6': '1,5', 'C10': '1,5', 'C16': '2,5', 'C20': '4', 'C25': '4', 'C63': '16'}[rating]
    return f'ВВГнг(А)-LS {5 if poles == 3 else 3}×{mm}'

def table(x, y, cols, rows, fs=13, rh=19):
    """таблица: cols = [(заголовок, ширина)], rows = [[ячейки], fill]"""
    s = ''; xx = x
    tw = sum(w for _, w in cols)
    s += f'<rect x="{x}" y="{y}" width="{tw}" height="{rh + 4}" fill="#37474f"/>'
    for h, w in cols:
        s += f'<text x="{xx + 6}" y="{y + rh - 2}" font-size="{fs}" font-weight="bold" fill="#fff">{esc(h)}</text>'; xx += w
    yy = y + rh + 4
    for cells, fill in rows:
        s += f'<rect x="{x}" y="{yy}" width="{tw}" height="{rh}" fill="{fill}" stroke="#bdbdbd" stroke-width=".6"/>'
        xx = x
        for (h, w), c in zip(cols, cells):
            s += f'<text x="{xx + 6}" y="{yy + rh - 5}" font-size="{fs}">{esc(c)}</text>'; xx += w
        yy += rh
    return s, yy

# ================= ЛИСТ 2а: силовая часть =================
def sheet2a():
    global PT
    PT = 0.667; _SYM.clear(); sh = Sheet()
    G3 = {q[0]: q for q in CS.G3}; RC = CS.RCD; LI = CS.LIGHT
    rails = {}   # номер рейки → [устройства]
    rails[6] = [mcb_main('QF1'), kv1('KV1'), dblock('XN1', 'N', 'XN1'), dblock('XN2', 'N', 'XN2')]
    rails[7] = [mcb(q[0], 3, q[2]) for q in CS.G3[:5]] + [dblock('XL1', 'L', 'XL1'), dblock('XL2', 'L', 'XL2'), dblock('XL3', 'L', 'XL3')]
    r8 = [mcb(q[0], 3, q[2]) for q in CS.G3[5:]] + [mcb(g[0], 1, g[1]) for g in CS.G1]
    for q, ph, gs in RC[:2]: r8 += [rccb(q)] + [mcb(g[0], 1, g[1]) for g in gs]
    rails[8] = r8
    rails[9] = sum([[rccb(q)] + [mcb(g[0], 1, g[1]) for g in gs] for q, ph, gs in RC[2:6]], [])
    rails[10] = sum([[rccb(q)] + [mcb(g[0], 1, g[1]) for g in gs] for q, ph, gs in RC[6:]], [])
    rails[11] = [mcb(g[0], 1, g[1]) for g in LI]
    rails[12] = [nbar(f'N{i}', f'N{i}') for i in range(1, 10)]
    rails[13] = [nbar('XN3', 'XN3'), nbar('XN4', 'XN4'), nbar('XPE1', 'PE'), nbar('XPE2', 'PE')]
    # PE-блоки — зелёные
    for d in rails[13][2:]:
        d.sid = fig('ekf_blk_s.svg', tint={'#d9d9d9': '#a5d6a7', '#bfbfbf': '#81c784', '#a6a6a6': '#66bb6a', '#ffffff': '#e8f5e9'})
    X0 = 330; top0 = 170; DH = 85 * 2.835 * PT; GAP = (H - 230 - top0 - 8 * DH) / 9; pitch = DH + GAP
    order = [6, 7, 8, 9, 10, 11, 12, 13]
    ry = {}; slots = {}; xmax = 0
    for i, r in enumerate(order):
        y = top0 + GAP + i * pitch; ry[r] = y
        x = X0 + 70; slots[i] = []
        for j, d in enumerate(rails[r]):
            if j and (d.tag.startswith('Q') and not d.tag.startswith('QF') or d.tag in ('KV1', 'XL1', 'XN1', 'QF10')):
                slots[i].append(x + 9); x += 18
            d.place(x, y + (DH - d.h) / 2); x += d.w + 1
            if d.tag.startswith('Q') and not d.tag.startswith('QF'):
                slots[i].append(x + 9); x += 18
        xmax = max(xmax, x)
    railc = [ry[r] + DH / 2 for r in order]
    gaps = [(ry[r] - GAP, ry[r]) for r in order] + [(ry[order[-1]] + DH, ry[order[-1]] + DH + GAP)]
    def gap_of(y, side):
        for i, r in enumerate(order):
            if ry[r] - 2 <= y <= ry[r] + DH + 2: return i if side == 'top' else i + 1
        return 0
    rx0, rx1 = X0 - 40, xmax + 520
    router = Router(gaps, (X0 + 40, 7), (xmax + 30, 7)); router.mid = 0; router.m_top = 58; router.m_bot = 54
    def slot_for(ga, gb, ax, bx, used={}):
        rail = min(ga, gb)            # промежуток над рейкой i = i, под рейкой = i+1
        cand = slots.get(rail, [])
        if not cand: return None
        lo, hi = min(ax, bx) - 60, max(ax, bx) + 60
        c = [x for x in cand if lo <= x <= hi]
        if not c: return None
        x = min(c, key=lambda v: abs(v - (ax + bx) / 2)); k = used.get(x, 0); used[x] = k + 1
        return x + (k % 3 - 1) * 5
    router.slot_for = slot_for
    D = {d.tag: d for r in rails.values() for d in r}
    body = rack(rx0, rx1, top0, gaps[-1][1] + 10, railc)
    # --- ввод ---
    q1 = D['QF1']; vx = rx0 - 10
    inp = ''
    for i, (n, ph) in enumerate([('1', 'A'), ('3', 'B'), ('5', 'C'), ('N', 'N')]):
        x, y, sd = q1.t(n); yl = gaps[0][0] + 50 + i * 12
        d = rpath([(110, yl), (x, yl), (x, y)])
        inp += f'<path d="{d}" fill="none" stroke="#000" stroke-opacity=".35" stroke-width="7"/><path d="{d}" fill="none" stroke="{WC[ph]}" stroke-width="5.4"/>' + ferrule(x, y, 'top', WC[ph], {'A': 'L1', 'B': 'L2', 'C': 'L3', 'N': 'N'}[ph])
    inp += f'<text x="80" y="{gaps[0][0] + 36}" font-size="16" font-weight="bold">Ввод ~380 В: ВВГнг(А)-LS 5×16 мм²</text>'
    pex, pey, _ = D['XPE1'].t('IN')
    yl = gaps[0][0] + 50 + 4 * 12
    d = rpath([(110, yl), (rx0 + 20, yl), (rx0 + 20, gaps[-1][0] + 60), (pex, gaps[-1][0] + 60), (pex, pey)])
    inp += f'<path d="{d}" fill="none" stroke="#000" stroke-opacity=".35" stroke-width="7"/><path d="{d}" fill="none" stroke="#fdd835" stroke-width="5.4"/><path d="{d}" fill="none" stroke="{WC["PE"]}" stroke-width="5.4" stroke-dasharray="14 10"/>' + ferrule(pex, pey, 'top', WC['PE'], 'PE')
    # --- QF1 → распределительные блоки XL1-3, XN1 ---
    for n, blk, ph in [('2', 'XL1', 'A'), ('4', 'XL2', 'B'), ('6', 'XL3', 'C'), ("N'", 'XN1', 'N')]:
        sh.wire(q1.t(n), D[blk].t('IN'), WC[ph], PHN.get(ph, 'N'), PHN.get(ph, 'N'), width=5)
    sh.wire(D['XN1'].t('o1'), D['XN2'].t('IN'), WC['N'], 'N', 'N', width=5)
    # --- KV1 контроль: от блоков ---
    for n, blk, ph in [('L1', 'XL1', 'A'), ('L2', 'XL2', 'B'), ('L3', 'XL3', 'C'), ('N', 'XN1', 'N')]:
        sh.wire(D[blk].t('o1' if blk != 'XN1' else 'o2'), D['KV1'].t(n), WC[ph], PHN.get(ph, 'N'), PHN.get(ph, 'N'), width=2.6)
    # --- гребёнки 3ф ---
    combs = ''
    c1 = [D[q] for q in ['QF2', 'QF3', 'QF4', 'QF5', 'QF6']]
    combs += comb(c1, lambda d: ['1', '3', '5'], 'ABC')
    c2 = [D[q] for q in ['QF7', 'QF8', 'QF9', 'QF10', 'QF11', 'QF12']]
    combs += comb(c2, lambda d: ['1', '3', '5'] if len(d.tnorm) == 6 else ['1'], 'ABC')
    c3 = [D[g[0]] for g in LI]
    combs += comb(c3, lambda d: ['1'], 'ABC')
    outs = {'XL1': ['o2', 'o3', 'o4', 'o5', 'o6', 'o7'], 'XL2': ['o2', 'o3', 'o4', 'o5', 'o6', 'o7'], 'XL3': ['o2', 'o3', 'o4', 'o5', 'o6', 'o7'],
            'XN1': ['o3', 'o4', 'o5', 'o6', 'o7'], 'XN2': ['o1', 'o2', 'o3', 'o4', 'o5', 'o6', 'o7']}
    take = lambda b: D[b].t(outs[b].pop(0))
    for d0, p in [(c1[0], ['1', '3', '5']), (c2[0], ['1', '3', '5'])]:
        for n, ph in zip(p, 'ABC'):
            sh.wire(take('XL' + str('ABC'.index(ph) + 1)), d0.t(n), WC[ph], PHN[ph], PHN[ph], width=4)
    for i, ph in enumerate('ABC'):
        sh.wire(take('XL' + str(i + 1)), c3[i].t('1'), WC[ph], PHN[ph], PHN[ph], width=3.4)
    # --- УЗО: питание L от блоков фаз, N от XN; выход L → гребёнка группы, N → свой блок Nk ---
    for k, (q, ph, gs) in enumerate(RC):
        dq = D[q]; grp = [D[g[0]] for g in gs]
        sh.wire(take('XL' + str('ABC'.index(ph) + 1)), dq.t('1'), WC[ph], PHN[ph], PHN[ph])
        sh.wire(take('XN1' if outs['XN1'] else 'XN2'), dq.t('N'), WC['N'], 'N', 'N')
        combs += comb(grp, lambda d: ['1'])
        sh.wire(dq.t('2'), grp[0].t('1'), WC[ph], q + '.2', PHN[ph])
        sh.wire(dq.t("N'"), D[f'N{k + 1}'].t('IN'), WC['N'], q + '.N', q + '.N')
        for j, (g, r, name) in enumerate(gs):
            sh.stub(D[g].t('2'), WC[ph], g, '')
            if j < 4: sh.stub(D[f'N{k + 1}'].t(f'o{j + 1}'), WC['N'], 'N' + g[2:])
            else: sh.stub(D[f'N{k + 1}'].t(['i2', 'i3'][j - 4]), WC['N'], 'N' + g[2:])
    # --- отходящие: 3ф, БП, освещение ---
    for q in CS.G3:
        for n, ph in zip(['2', '4', '6'], 'ABC'): sh.stub(D[q[0]].t(n), WC[ph], q[0] if ph == 'B' else PHN[ph])
    for g in CS.G1: sh.stub(D[g[0]].t('2'), WC[g[2]], g[0])
    for g in LI: sh.stub(D[g[0]].t('2'), WC[g[2]], g[0])
    # N освещения и БП: XN2 → XN3/XN4 → отходящие N
    sh.wire(take('XN2'), D['XN3'].t('IN'), WC['N'], 'N', 'N')
    sh.wire(take('XN2'), D['XN4'].t('IN'), WC['N'], 'N', 'N')
    nl = [g[0] for g in CS.G1] + [g[0] for g in LI]
    nslots = [('XN3', p) for p in ['i2', 'i3', 'o1', 'o2', 'o3', 'o4']] + [('XN4', p) for p in ['i2', 'i3', 'o1', 'o2', 'o3', 'o4']]
    for (b, p), g in zip(nslots, nl): sh.stub(D[b].t(p), WC['N'], 'N' + g[2:])
    # PE отходящих — пучком
    for b in ('XPE1', 'XPE2'):
        for p in ['o1', 'o2', 'o3', 'o4']: sh.stub(D[b].t(p), WC['PE'], 'PE')
    sh.wire(D['XPE1'].t('i3'), D['XPE2'].t('IN'), WC['PE'], 'PE', 'PE', width=5)
    # --- отрисовка ---
    w_s, f_s = render_wires(sh, router, gap_of)
    devs = ''.join(d.svg() for r in rails.values() for d in r)
    for r in order:
        body += f'<text x="{X0 - 70}" y="{railc[order.index(r)] + 6:.0f}" font-size="15" fill="#555" text-anchor="end">Рейка {r}</text>'
    body += devs + combs + w_s + inp + f_s
    # --- кабельный журнал ---
    tx = rx1 + 60
    rows = []
    for q in CS.G3: rows.append(([q[0], 'ABC', f'{q[2]} 3P', q[4], cable(q[2], 3)], '#eeeeee'))
    for g in CS.G1: rows.append(([g[0], PHN[g[2]], g[1], g[3], cable(g[1], 1)], CS.PHF[g[2]]))
    for q, ph, gs in RC:
        for g, r, name in gs: rows.append(([g, PHN[ph] + ' / ' + q, r, name, cable(r, 1)], CS.PHF[ph]))
    for g in LI: rows.append(([g[0], PHN[g[2]], g[1], g[3], cable(g[1], 1)], CS.PHF[g[2]]))
    half = (len(rows) + 1) // 2
    cols = [('Маркер', 84), ('Фаза', 104), ('Ном.', 70), ('Назначение', 360), ('Кабель', 200)]
    body += f'<text x="{tx}" y="200" font-size="22" font-weight="bold">Отходящие линии (маркеры на проводах = обозначение автомата)</text>'
    t1, _ = table(tx, 214, cols, rows[:half], fs=15, rh=23); t2, yend = table(tx + 850, 214, cols, rows[half:], fs=15, rh=23)
    body += t1 + t2
    yn = 214 + 27 + half * 23 + 50
    legend = [(WC['A'], 'L1 (A) — серый'), (WC['B'], 'L2 (B) — красный'), (WC['C'], 'L3 (C) — чёрный'), (WC['N'], 'N — синий'), (WC['PE'], 'PE — жёлто-зелёный')]
    body += f'<text x="{tx}" y="{yn}" font-size="18" font-weight="bold">Цвета проводов</text>'
    for i, (c, t) in enumerate(legend):
        body += f'<path d="M{tx + i * 290} {yn + 26}h60" stroke="{c}" stroke-width="6"/><text x="{tx + i * 290 + 70}" y="{yn + 31}" font-size="15">{t}</text>'
    body += ferrule(tx + 20, yn + 70, 'bot', '#000', 'QF13') + f'<text x="{tx + 40}" y="{yn + 92}" font-size="15">— наконечник НШВИ + маркер (обозначение аппарата / цепи)</text>'
    note, _ = CS.notes_box(tx, yn + 160, 1650, 'Обратить внимание', [
        'Аппараты показаны фигурами Systeme Electric (Systeme9) из вашей библиотеки; в щите стоят CHINT — габариты и расположение клемм те же (1 модуль = 18 мм), номиналы — как на листе 1, сверить с бирками.',
        'Ввод: QF1 4P C63 (10 кА) → распределительные блоки XL1–XL3 (L1–L3) и XN1/XN2 (N). Сечение перемычек от QF1 к блокам — как у вводного кабеля (16 мм²).',
        'Трёхфазные группы QF2–QF6 и QF7–QF12 запитаны гребёнками 3ф от блоков фаз; гребёнку не нагружать больше её номинала (обычно 63 А) — проверить суммарный ток плит.',
        'KV1 (реле напряжения 3ф) на фото без контактора: само по себе нагрузку не отключает — проверить, куда заведены его контакты 11-12-14.',
        'Каждое УЗО Q1–Q9: L — от блока своей фазы, N — от XN; выход N только на свой блок N1–N9. Нули разных УЗО не объединять (на фото 5 блоков N на рейке 12 — проверить разделение).',
        'Группы освещения QF50–QF62 и БП QF10–QF12 — без УЗО; их N — от XN3/XN4. Цепи QF51–QF56 идут на реле WB-MR6C (лист 2б), QF10–QF12 — на БП U1–U3.',
        'Все многопроволочные жилы — в наконечниках НШВИ, маркировка на обоих концах; отходящие кабели — вниз из шкафа (марка по таблице).'], fs=16)
    body += note
    defs = ''.join(v[0] for v in _SYM.values())
    return frame(body, 'Лист 2а. Монтажная схема щита — силовая часть', 'Рейки 6–13: ввод, распределительные блоки, автоматы, УЗО, шины N/PE; провода, наконечники, маркировка', '2а', 5, defs)

# ================= фигуры автоматики =================
def _rows(sid, specs):
    """specs: [(r, 'top'|'bot', [имена слева направо])] — клеммы по найденным винтам фигуры"""
    _, cv, vb, s = _SYM[sid]; d = {}
    cs = circles(s)
    for r, side, names in specs:
        pts = sorted({(round((x - cv[0]) / cv[2], 3), round((y - cv[1]) / cv[3], 3)) for rr, x, y in cs if abs(rr - r) < 0.15 and (((y - cv[1]) / cv[3] < 0.2) if side == 'top' else ((y - cv[1]) / cv[3] > 0.8))})
        for n, (fx, fy) in zip(names, pts):
            if n: d[n] = (fx, fy, side)
    return d

def wb(tag, kind):
    if kind == 'led':
        sid = fig('wb_led.svg'); t = _rows(sid, [(5.1, 'top', ['+', '1', '2', '3', '4', '-']), (3.5, 'bot', ['V+', 'GND', 'A', 'B', 'I1', 'I2', 'I3', 'I4'])])
    elif kind == 'mr6c':
        sid = fig('wb_mr6c2.svg'); t = _rows(sid, [(5.1, 'top', ['K1', 'K2', 'K3', 'COM1', 'COM2', 'K4', 'K5', 'K6']), (3.5, 'bot', ['V+', 'GND', 'A', 'B', 'I0', 'I1', 'I2', 'I3', 'I4', 'I5', 'I6', 'iGND'])])
    elif kind == 'mcm8':
        sid = fig('wb_mcm8.svg'); t = _rows(sid, [(3.5, 'top', ['1', '2', '3', 'iG1', '4', '5', '6', 'iG2']), (3.5, 'bot', ['V+', 'GND', 'A', 'B', 'iG3', '8', 'iG4', '7'])])
    elif kind == 'ups':
        sid = fig('wb_ups2.svg'); t = _rows(sid, [(5.1, 'top', ['Vin', 'GND', 'GND2', 'Vout']), (3.5, 'bot', ['GNDb', 'Vb', 'S1', 'S2'])])
    elif kind == 'wb7':
        sid = fig('wb7.svg')
        t = _rows(sid, [(3.5, 'top', ['GND', 'V1+', 'V2+', 'O1', 'O2', 'O3', 'O1b', 'O2b', 'O3b', 'O1c', 'O2c', 'O3c']),
                        (3.5, 'bot', ['A1', 'A2', 'A3', 'D1', '5V', 'GNDw', 'W1', 'W2', 'Vout1', 'GND1', 'A', 'B', 'Vout2', 'GND2', 'AL', 'BH'])])
    return Dev(tag, sid, t)

def psu(tag, kind):
    if kind == '480':
        sid = fig('ndr480.svg'); t = _rows(sid, [(8.5, 'top', ['-V', '-V2', '+V', '+V2']), (8.5, 'bot', ['PE', 'N', 'L'])])
    else:
        sid = fig('ndr75.svg', repl={'NDR-75-12': 'NDR-75-24'}); t = _rows(sid, [(5.7, 'top', ['-V', '-V2', '+V', '+V2']), (5.7, 'bot', ['PE', 'N', 'L'])])
    return Dev(tag, sid, t)

def term(tag, label=''):
    sid = fig('term.svg'); return Dev(tag, sid, {'a': (0.5, 0.076, 'top'), 'b': (0.5, 0.924, 'bot')}, label=label)

def layout(rails, order, X0, top0, bottom):
    """раскладка реек разной высоты; промежутки делятся поровну"""
    hs = [max(d.h for d in rails[r]) for r in order]
    gap = (bottom - top0 - sum(hs)) / (len(order) + 1)
    ry, slots, y, xmax = {}, {}, top0 + gap, 0
    for i, r in enumerate(order):
        ry[r] = (y, hs[i]); x = X0 + 70; slots[i] = []
        for j, d in enumerate(rails[r]):
            if j and getattr(d, 'slot_before', False): slots[i].append(x + 9); x += 18
            d.place(x, y + (hs[i] - d.h) / 2); x += d.w + 1
        xmax = max(xmax, x); y += hs[i] + gap
    gaps = [(ry[r][0] - gap, ry[r][0]) for r in order] + [(ry[order[-1]][0] + hs[-1], ry[order[-1]][0] + hs[-1] + gap)]
    def gap_of(yy, side):
        for i, r in enumerate(order):
            if ry[r][0] - 2 <= yy <= ry[r][0] + ry[r][1] + 2: return i if side == 'top' else i + 1
        return 0
    return ry, slots, gaps, gap_of, xmax

def make_slot_for(slots):
    used = {}
    def slot_for(ga, gb, ax, bx):
        cand = slots.get(min(ga, gb), [])
        lo, hi = min(ax, bx) - 80, max(ax, bx) + 80
        c = [x for x in cand if lo <= x <= hi]
        if not c: return None
        x = min(c, key=lambda v: abs(v - (ax + bx) / 2)); k = used.get(x, 0); used[x] = k + 1
        return x + (k % 3 - 1) * 5
    return slot_for

def ext_wire(router, g, x_edge, term_pt, col, mark_t, label, width=3.4, lab_dy=0):
    """провод «с другого листа»: от края стойки по полосе к клемме"""
    x, y, sd = term_pt
    ly = router.lane(g, x_edge, x); router.lane(g, x_edge, x); router.lane(g, x_edge - 400, x_edge - 300)
    d = rpath([(x_edge, ly), (x, ly), (x, y)])
    s = f'<path d="{d}" fill="none" stroke="#000" stroke-opacity=".35" stroke-width="{width + 1.6}"/><path d="{d}" fill="none" stroke="{col}" stroke-width="{width}"/>'
    s += f'<path d="M{x_edge:.1f} {ly - 6:.1f}l-12 6l12 6z" fill="{col}"/>'
    s += ferrule(x, y, sd, col, mark_t)
    if label: s += f'<text x="{x_edge - 16:.1f}" y="{ly + 4 + lab_dy:.1f}" font-size="11" text-anchor="end" fill="#333">{esc(label)}</text>'
    return s

# ================= ЛИСТ 2б: автоматика =================
def sheet2b():
    global PT
    PT = 0.95; _SYM.clear(); sh = Sheet()
    rails = {}
    pe = [nbar('PE1', 'PE'), nbar('PE2', 'PE')]
    for d in pe: d.sid = fig('ekf_blk_s.svg', tint={'#d9d9d9': '#a5d6a7', '#bfbfbf': '#81c784', '#a6a6a6': '#66bb6a', '#ffffff': '#e8f5e9'})
    rails[1] = pe
    x24 = [term(f'X24:{i}', str(i)) for i in range(1, 5)]
    x1 = [term(f'X1:{i}', str(i)) for i in range(1, 21)]
    x1[0].slot_before = True
    nb = dblock('N1', 'N', 'N1'); nb.slot_before = True
    rails[2] = x24 + x1 + [nb]
    u = [psu('U1', '480'), psu('U2', '480'), psu('U3', '480')]
    x2 = [term(f'X2:{i}', str(i)) for i in range(1, 5)]; x2[0].slot_before = True
    rails[3] = u + x2
    D = [wb(f'D{i}', 'led') for i in range(1, 7)]; R = [wb(f'R{i}', 'mr6c') for i in range(1, 5)]
    R[0].slot_before = True
    rails[4] = D + R
    u4 = psu('U4', '75'); ups = wb('UPS', 'ups'); w7 = wb('WB7', 'wb7'); x3 = [term(f'X3:{i}', str(i)) for i in range(1, 5)]
    m1 = wb('M1', 'mcm8'); r5 = wb('R5', 'mr6c')
    ups.slot_before = True; w7.slot_before = True; x3[0].slot_before = True; m1.slot_before = True; r5.slot_before = True
    rails[5] = [u4, ups, w7] + x3 + [m1, r5]
    order = [1, 2, 3, 4, 5]
    X0 = 380
    ry, slots, gaps, gap_of, xmax = layout(rails, order, X0, 170, H - 120)
    rx0, rx1 = X0 - 40, xmax + 470
    router = Router(gaps, (X0 + 40, 7), (xmax + 30, 7)); router.mid = 0; router.m_top = 58; router.m_bot = 54
    router.slot_for = make_slot_for(slots)
    railc = [ry[r][0] + ry[r][1] / 2 for r in order]
    body = rack(rx0, rx1, 150, gaps[-1][1] - 40, railc)
    T_ = {d.tag: d for r in rails.values() for d in r}
    ext = ''
    # --- 230 В с листа 2а: БП U1–U3 (QF10–QF12), U4 (QF50); N — XN3; PE — шина PE ---
    gL = gap_of(u[0].t('L')[1], 'bot')
    for i, (q, ph) in enumerate([('QF10', 'A'), ('QF11', 'B'), ('QF12', 'C')]):
        ext += ext_wire(router, gL, rx0 - 4, u[i].t('L'), WC[ph], q, f'{q} (л. 2а) → U{i + 1}', lab_dy=0)
    sh.wire(nb.t('o5'), u[0].t('N'), WC['N'], 'N', 'N'); sh.wire(nb.t('o6'), u[1].t('N'), WC['N'], 'N', 'N'); sh.wire(nb.t('o7'), u[2].t('N'), WC['N'], 'N', 'N')
    g2 = gap_of(nb.t('IN')[1], 'top')
    ext += ext_wire(router, g2, rx0 - 4, nb.t('IN'), WC['N'], 'N', 'N от XN3 (л. 2а)')
    gU4 = gap_of(u4.t('L')[1], 'bot')
    ext += ext_wire(router, gU4, rx0 - 4, u4.t('L'), WC['A'], 'QF50', 'QF50 (л. 2а) → U4')
    sh.wire(nb.t('o4'), u4.t('N'), WC['N'], 'N', 'N')
    for i, d in enumerate(u + [u4]):
        sh.wire(d.t('PE'), pe[i // 2].t(['o1', 'o2', 'o3', 'o4'][i % 2 * 2]), WC['PE'], 'PE', 'PE', width=2.6)
    ext += ext_wire(router, 0, rx0 - 4, pe[0].t('IN'), WC['PE'], 'PE', 'PE от XPE (л. 2а)')
    sh.wire(pe[0].t('i3'), pe[1].t('IN'), WC['PE'], 'PE', 'PE')
    # --- 24 В ленты: U1→D1,D2; U2→D3,D4; U3→D5,D6 (силовые 2,5 мм²) ---
    for i in range(3):
        for j, dd in enumerate(D[2 * i: 2 * i + 2]):
            sh.wire(u[i].t('+V' if j == 0 else '+V2'), dd.t('V+'), WC['24'], f'+U{i + 1}', '+24', width=3.4)
            sh.wire(u[i].t('-V' if j == 0 else '-V2'), dd.t('GND'), WC['0V'], f'-U{i + 1}', '0V', width=3.4)
    # --- питание автоматики: U4 → UPS → WB7 ---
    sh.wire(u4.t('+V'), ups.t('Vin'), WC['24'], '+24', '+24'); sh.wire(u4.t('-V'), ups.t('GND'), WC['0V'], '0V', '0V')
    sh.wire(ups.t('Vout'), w7.t('V1+'), WC['24'], '+24', '+24'); sh.wire(ups.t('GND2'), w7.t('GND'), WC['0V'], '0V', '0V')
    # --- RS-485-1 шлейфом: WB7 → M1 → R5 → R4…R1 → D6…D1 (V+/GND/A/B, у WB-LED — только A/B/GND) ---
    chain = [w7, m1, r5] + R[::-1] + D[::-1]
    pins = lambda d, first=False: (['Vout1', 'GND1', 'A', 'B'] if d is w7 else ['V+', 'GND', 'A', 'B'])
    for a_, b_ in zip(chain, chain[1:]):
        pa, pb = pins(a_), pins(b_)
        led = b_ in D
        for k, (nm, col) in enumerate(zip(['V+', 'GND', 'A', 'B'], [WC['24'], WC['0V'], WC['RA'], '#bdbdbd'])):
            if led and nm == 'V+': continue
            if led and nm == 'GND' and a_ in D: continue
            sh.wire(a_.t(pa[k]), b_.t(pb[k]), col, '', '', width=2.0)
    # --- RS-485-2: датчики WB-MSW в зале — через клеммы X3 ---
    for i, (nm, col) in enumerate(zip(['Vout2', 'GND2', 'AL', 'BH'], [WC['24'], WC['0V'], WC['RA'], '#bdbdbd'])):
        sh.wire(w7.t(nm), x3[i].t('b'), col, '', '', width=2.0)
        sh.stub(x3[i].t('a'), col, ['+24', '0V', 'A', 'B'][i])
    # --- реле: COM от автоматов освещения (л. 2а), выходы K → клеммы X1 → люстры ---
    relmap = [('R1', 'COM1', 'K1', 'QF51', 'B', 'малый зал'), ('R1', 'COM2', 'K4', 'QF52', 'C', 'большой зал'), ('R2', 'COM1', 'K1', 'QF53', 'A', 'Flarity (БП трека)'),
              ('R2', 'COM2', 'K4', 'QF54', 'B', 'вход'), ('R3', 'COM1', 'K1', 'QF55', 'C', 'вывеска'), ('R3', 'COM2', 'K4', 'QF56', 'A', 'гирлянда')]
    gR = gap_of(R[0].t('K1')[1], 'top')
    for i, (rr, com, k, q, ph, name) in enumerate(relmap):
        dv = T_[rr]
        ext += ext_wire(router, gR, rx0 - 4, dv.t(com), WC[ph], q, f'{q} (л. 2а) → {rr}.{com}', width=2.6, lab_dy=0)
        sh.wire(dv.t(k), x1[i].t('b'), WC[ph], f'{rr}.{k}', f'{rr}.{k}', width=2.6)
        sh.stub(x1[i].t('a'), WC[ph], f'{rr}.{k}', name)
    # --- WB-MCM8: выключатели через клеммы X1:9…X1:16 ---
    ins = ['1', '2', '3', '4', '5', '6', '7', '8']
    names = ['кухня 1', 'кухня 2', 'бар 1', 'бар+вход гр.1', 'бар+вход гр.2', 'вход 1', 'вход 2', 'бар 2']
    for i, (inp, nm) in enumerate(zip(ins, names)):
        sh.wire(m1.t(inp), x1[8 + i].t('b'), WC['SIG'], f'M1.{inp}', f'IN{inp}', width=1.8)
        sh.stub(x1[8 + i].t('a'), WC['SIG'], f'IN{inp}', nm)
    sh.wire(m1.t('iG1'), x1[16].t('b'), WC['0V'], 'iGND', 'iGND', width=1.8); sh.stub(x1[16].t('a'), WC['0V'], 'iGND', 'общий выключ.')
    # --- WB-LED выходы → ленты MIX (вверх из шкафа) ---
    zones = [('стойки', 'окна'), ('стойки 2', 'бар низ'), ('бар верх', 'плинтус бар'), ('плинтус зал', ''), ('резерв', ''), ('резерв', '')]
    for i, dd in enumerate(D):
        sh.stub(dd.t('+'), WC['24'], f'+D{i + 1}')
        for ch in '1234':
            sh.stub(dd.t(ch), '#ff9800' if ch in '13' else '#4fc3f7', f'D{i + 1}.{ch}')
    # --- отрисовка ---
    w_s, f_s = render_wires(sh, router, gap_of)
    devs = ''.join(d.svg() for r in rails.values() for d in r)
    for i, r in enumerate(order):
        body += f'<text x="{X0 - 70}" y="{railc[i] + 6:.0f}" font-size="15" fill="#555" text-anchor="end">Рейка {r}</text>'
    body += devs + w_s + ext + f_s
    tx = rx1 + 60
    rows = [(['+24 / 0V', 'питание 24 В (U1–U4, WB-UPS)', 'красный / чёрный'], '#ffebee'), (['A / B', 'RS-485 (шлейф 4 провода с V+ и GND)', 'жёлтый / белый'], '#fffde7'),
            (['IN1–IN8', 'входы WB-MCM8 ← клавишные выключатели', 'фиолетовый'], '#f3e5f5'), (['D*.1…4', 'выходы WB-LED → ленты MIX (WW / CW)', 'оранжевый / голубой'], '#fff3e0'),
            (['R*.K*', 'выходы реле 230 В → люстры, вывеска, гирлянда', 'цвет фазы'], '#eeeeee')]
    tb, ye = table(tx, 214, [('Маркер', 140), ('Цепь', 520), ('Цвет', 230)], rows, fs=15, rh=24)
    body += f'<text x="{tx}" y="200" font-size="22" font-weight="bold">Цепи автоматики</text>' + tb
    rows2 = [([q, f'{rr}.{k}', f'X1:{i + 1}', name], CS.PHF[ph]) for i, (rr, com, k, q, ph, name) in enumerate(relmap)]
    rows2 += [(['—', f'M1.{inp}', f'X1:{9 + i}', 'выключатель: ' + nm], '#f3e5f5') for i, (inp, nm) in enumerate(zip(ins, names))]
    tb2, ye2 = table(tx, ye + 40, [('Автомат', 110), ('Канал', 110), ('Клемма', 110), ('Нагрузка / вход', 560)], rows2, fs=15, rh=24)
    body += f'<text x="{tx}" y="{ye + 30}" font-size="20" font-weight="bold">Реле и входы → клеммник X1</text>' + tb2
    note, _ = CS.notes_box(tx, ye2 + 60, 900, 'Обратить внимание', [
        'WB-MR6C v.2: каналы K1–K3 имеют общий COM1, K4–K6 — COM2. Шесть разных автоматов на одни COM не завести, поэтому каждая нагрузка — на свой COM: R1.K1/K4, R2.K1/K4, R3.K1/K4. Сверить с фактическим монтажом.',
        'Каждый NDR-480-24 питает два WB-LED (по 2 провода 2,5 мм² на диммер); минусы БП U1–U3 и GND шины RS-485 объединены через GND диммеров — так и должно быть, иначе помехи по RS-485.',
        'Шлейф RS-485-1: WB7 → M1 → R5 → R4…R1 → D6…D1. Модули реле и MCM8 питаются 24 В по этому же шлейфу от WB-UPS; WB-LED — от своих БП (V+ шлейфа к ним не заводить). На D1 — терминатор 120 Ом.',
        'RS-485-2 — отдельная линия к восьми WB-MSW в зале через клеммы X3 (витая пара, A/B + 24 В/GND).',
        'Проходные выключатели бар/вход — параллельно на один вход MCM8 (IN4, IN5), общий провод — iGND через X1:17.',
        'Клеммник X24 и X2 — назначение по фото не определяется (24 В распределение / резерв) — уточнить.'], fs=16)
    body += note
    defs = ''.join(v[0] for v in _SYM.values())
    return frame(body, 'Лист 2б. Монтажная схема щита — автоматика Wiren Board', 'Рейки 1–5: шина PE, клеммники, БП Mean Well, WB-LED, WB-MR6C, WB7, WB-UPS, WB-MCM8; провода, наконечники, маркировка', '2б', 5, defs)

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    open(os.path.join(out, 'cafe-2a.svg'), 'w').write(sheet2a())
    open(os.path.join(out, 'cafe-2b.svg'), 'w').write(sheet2b())
    print('ok')
