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
LAST = {}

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
        self.cols = {}            # x → занятые интервалы по y
        self.need = {}            # промежуток → сколько полос понадобилось
        self.out = []
    def lane(self, g, x0, x1, pref=None):
        y0, y1 = self.gaps[g]; a, b = min(x0, x1) - 7, max(x0, x1) + 7
        top = y0 + (self.m_top if g > 0 else getattr(self, 'g0_top', 20)); bot = y1 - (self.m_bot if g < len(self.gaps) - 1 else 20)
        n = max(int((bot - top) / 5), 1)
        order = list(range(n))
        if pref == 'low': order = order[::-1]
        for k in order:
            if k >= len(order) - 0: pass
            if all(b < u or a > v for u, v in self.lanes.get((g, k), [])):
                self.need[g] = max(self.need.get(g, 0), k + 1)
                self.lanes.setdefault((g, k), []).append((a, b)); return top + 3 + k * 5
        self.overflow = getattr(self, 'overflow', 0) + 1; self.need[g] = self.need.get(g, 0) + 1
        return (top + bot) / 2
    def corridor(self, side, ga, gb, ax, bx):
        """вертикаль в свободном коридоре: правее (левее) всех промежуточных реек, ближе к клеммам"""
        lo, hi = min(ga, gb), max(ga, gb)
        mids = range(lo, hi)
        ext = getattr(self, 'rail_ext', None)
        if ext and len(mids):
            if side == 'R': base = max(ext[i][1] for i in mids) + 14; base = max(base, min(max(ax, bx), self.tr[0]) if False else base)
            else: base = min(ext[i][0] for i in mids) - 14
        else:
            base = self.tr[0] if side == 'R' else self.tl[0]
        ya, yb = self.gaps[lo][0], self.gaps[hi][1]
        step = 7 if side == 'R' else -7
        x = base
        for k in range(200):
            if all(yb < u or ya > v for u, v in self.cols.get(round(x), [])): return x
            x += step
        return base
    def take_col(self, x, ya, yb):
        self.cols.setdefault(round(x), []).append((min(ya, yb) - 6, max(ya, yb) + 6))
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
            tx = router.corridor(side, ga, gb, ax, bx)
            la = router.lane(ga, ax, tx); lb = router.lane(gb, bx, tx)
            router.take_col(tx, la, lb)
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

def frame(body, title, sub, page, total, defs):
    stamp = CS.stamp_svg(W, H, title, page, total, fs=21)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}"><defs>{defs}</defs>'
            f'<rect width="{W}" height="{H}" fill="#fff"/><rect x="24" y="24" width="{W - 48}" height="{H - 48}" fill="none" stroke="#333" stroke-width="2.5"/>'
            f'<text x="70" y="88" font-size="40" font-weight="bold">{esc(title)}</text><text x="70" y="126" font-size="22" fill="#555">{esc(sub)}</text>{body}{stamp}</svg>')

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
def sheet2a(need=None):
    global PT
    PT = 0.62; _SYM.clear(); sh = Sheet()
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
    X0 = 330; top0 = 170; DH = 85 * 2.835 * PT; GS = gap_sizes(9, H - 230 - top0 - 8 * DH, need); GS[0] = max(GS[0], 72 + 54 + 5 * ((need or {}).get(0, 4) + 1))
    order = [6, 7, 8, 9, 10, 11, 12, 13]
    ry = {}; slots = {}; xmax = 0
    for i, r in enumerate(order):
        y = top0 + sum(GS[:i + 1]) + i * DH; ry[r] = y
        x = X0 + 70; slots[i] = []
        for j, d in enumerate(rails[r]):
            if j and (d.tag.startswith('Q') and not d.tag.startswith('QF') or d.tag in ('KV1', 'XL1', 'XN1', 'QF10')):
                slots[i].append(x + 9); x += 18
            d.place(x, y + (DH - d.h) / 2); x += d.w + 1
            if d.tag.startswith('Q') and not d.tag.startswith('QF'):
                slots[i].append(x + 9); x += 18
        xmax = max(xmax, x)
    railc = [ry[r] + DH / 2 for r in order]
    gaps = [(ry[r] - GS[i], ry[r]) for i, r in enumerate(order)] + [(ry[order[-1]] + DH, ry[order[-1]] + DH + GS[-1])]
    def gap_of(y, side):
        for i, r in enumerate(order):
            if ry[r] - 2 <= y <= ry[r] + DH + 2: return i if side == 'top' else i + 1
        return 0
    rx0, rx1 = X0 - 40, xmax + 260
    router = Router(gaps, (X0 + 40, 7), (xmax + 30, 7)); router.mid = 0; router.m_top = 58; router.m_bot = 54; router.g0_top = 72
    router.rail_ext = [(min(d.x for d in rails[r]), max(d.x + d.w for d in rails[r])) for r in order]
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
    # --- ввод: сверху справа (сторона силовых кабелей; RS-485 — слева, лист 2б) ---
    q1 = D['QF1']; inp = ''
    for i, (n, ph) in enumerate([('1', 'A'), ('3', 'B'), ('5', 'C'), ('N', 'N')]):
        x, y, sd = q1.t(n); yl = gaps[0][0] + 14 + i * 13; xin = rx1 - 66 - i * 14
        d = rpath([(xin, top0 - 40), (xin, yl), (x, yl), (x, y)])
        inp += f'<path d="{d}" fill="none" stroke="#000" stroke-opacity=".35" stroke-width="7"/><path d="{d}" fill="none" stroke="{WC[ph]}" stroke-width="5.4"/>' + ferrule(x, y, 'top', WC[ph], {'A': 'L1', 'B': 'L2', 'C': 'L3', 'N': 'N'}[ph])
    inp += f'<text x="{rx1 + 14}" y="{top0 - 14}" font-size="21" font-weight="bold">← Ввод ~380 В: ВВГнг(А)-LS 5×16 мм², сверху справа</text>'
    pex, pey, _ = D['XPE1'].t('IN'); xin = rx1 - 66 - 4 * 14
    d = rpath([(xin, top0 - 40), (xin, gaps[-1][0] + 40), (pex, gaps[-1][0] + 40), (pex, pey)])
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
    w_s, f_s = render_wires(sh, router, gap_of); LAST['need'] = dict(router.need); LAST['over'] = getattr(router, 'overflow', 0)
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
    cols = [('Маркер', 100), ('Фаза', 125), ('Ном.', 82), ('Назначение', 600), ('Кабель', 245)]
    body += f'<text x="{tx}" y="200" font-size="26" font-weight="bold">Отходящие линии (маркеры на проводах = обозначение автомата)</text>'
    t1, _ = table(tx, 214, cols, rows[:half], fs=19.5, rh=30); t2, yend = table(tx + 1185, 214, cols, rows[half:], fs=19.5, rh=30)
    body += t1 + t2
    yn = 214 + 34 + half * 30 + 55
    legend = [(WC['A'], 'L1 (A) — серый'), (WC['B'], 'L2 (B) — красный'), (WC['C'], 'L3 (C) — чёрный'), (WC['N'], 'N — синий'), (WC['PE'], 'PE — жёлто-зелёный')]
    body += f'<text x="{tx}" y="{yn}" font-size="24" font-weight="bold">Цвета проводов</text>'
    for i, (c, t) in enumerate(legend):
        body += f'<path d="M{tx + i * 420} {yn + 30}h70" stroke="{c}" stroke-width="7"/><text x="{tx + i * 420 + 82}" y="{yn + 37}" font-size="20">{t}</text>'
    body += ferrule(tx + 20, yn + 70, 'bot', '#000', 'QF13') + f'<text x="{tx + 44}" y="{yn + 100}" font-size="20">— наконечник НШВИ и маркер с обозначением аппарата или цепи</text>'
    note, _ = CS.notes_box(tx, yn + 170, 2150, 'Примечания', ['Аппараты показаны фигурами Systeme Electric (Systeme9). В щите установлены автоматы CHINT с теми же габаритами (1 модуль — 18 мм) и тем же расположением клемм, поэтому схема подключения не меняется. Номиналы указаны по листу 1 и требуют сверки с маркировкой.', 'Вводной кабель завести в шкаф сверху справа и подключить к автомату QF1 4P C63 (10 кА). От QF1 перемычками того же сечения (16 мм²) запитать распределительные блоки фаз XL1–XL3 и блок нуля XN1.', 'Трёхфазные группы QF2–QF6 и QF7–QF12 запитать гребёнчатыми шинами от блоков фаз. Суммарный ток групп на одной гребёнке не должен превышать её номинал (обычно 63 А), поэтому необходимо проверить его по мощности плит и кухонного оборудования.', 'Реле напряжения KV1 на фото установлено без контактора, поэтому само по себе нагрузку не отключает. Необходимо проверить, куда заведены его контакты 11-12-14, и при необходимости добавить контактор на вводе.', 'Каждое УЗО Q1–Q9 подключить так: фазу — от блока своей фазы, ноль — от блока XN. Ноль после УЗО вывести только на свой блок N1–N9. Объединять нули разных УЗО нельзя, так как это приводит к ложным срабатываниям. На фото на рейке 12 установлено 5 блоков N, поэтому необходимо проверить, как нули разделены фактически.', 'Группы освещения QF50–QF62 и питание блоков 24 В (QF10–QF12) подключены без УЗО, их нули берутся с блоков XN3 и XN4. Автоматы QF51–QF56 питают общие клеммы COM реле WB-MR6C, а QF10–QF12 — блоки питания U1–U3 (лист 2б).', 'Силовые кабели (ввод, трёхфазные и групповые линии) вводить и выводить с правой стороны шкафа. Кабели RS-485 и датчиков вести по левой стороне отдельными пучками и не прокладывать рядом с силовыми (лист 2б).', 'Все многопроволочные жилы оконцевать наконечниками НШВИ и промаркировать с обеих сторон по таблице отходящих линий.'], fs=23)
    body += note
    defs = ''.join(v[0] for v in _SYM.values())
    return frame(body, 'Лист 2а. Монтажная схема щита — силовая часть', 'Рейки 6–13: ввод, распределительные блоки, автоматы, УЗО, шины N/PE; провода, наконечники, маркировка', 2, 5, defs)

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

def gap_sizes(n, total, need, m_top=58, m_bot=54, step=5):
    """высоты промежутков: каждому — сколько нужно полос (с прошлого прохода), остаток поровну"""
    if not need: return [total / n] * n
    want = [m_top + m_bot + step * (need.get(g, 0) + 1) for g in range(n)]
    extra = total - sum(want)
    if extra < 0:
        k = total / sum(want); return [w * k for w in want]
    return [w + extra / n for w in want]

def layout(rails, order, X0, top0, bottom, lx=70, need=None):
    """раскладка реек разной высоты; промежутки делятся поровну"""
    hs = [max(d.h for d in rails[r]) for r in order]
    gs = gap_sizes(len(order) + 1, bottom - top0 - sum(hs), need, 60, 56)
    ry, slots, y, xmax = {}, {}, top0 + gs[0], 0
    for i, r in enumerate(order):
        ry[r] = (y, hs[i]); x = X0 + lx; slots[i] = []
        for j, d in enumerate(rails[r]):
            if j and getattr(d, 'slot_before', False): slots[i].append(x + 9); x += 18
            d.place(x, y + (hs[i] - d.h) / 2); x += d.w + 1
        xmax = max(xmax, x); y += hs[i] + gs[i + 1]
    gaps = [(ry[r][0] - gs[i], ry[r][0]) for i, r in enumerate(order)] + [(ry[order[-1]][0] + hs[-1], ry[order[-1]][0] + hs[-1] + gs[-1])]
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

def ext_wire(router, g, x_edge, term_pt, col, mark_t, label, width=3.4, lab_dy=0, right=False):
    """провод «с другого листа»: от края стойки по полосе к клемме"""
    x, y, sd = term_pt
    ly = router.lane(g, x_edge, x); router.lane(g, x_edge, x); router.lane(g, x_edge, x)
    d = rpath([(x_edge, ly), (x, ly), (x, y)])
    s = f'<path d="{d}" fill="none" stroke="#000" stroke-opacity=".35" stroke-width="{width + 1.6}"/><path d="{d}" fill="none" stroke="{col}" stroke-width="{width}"/>'
    s += f'<path d="M{x_edge + (-12 if right else 0):.1f} {ly:.1f}l12 -6v12z" fill="{col}"/>' if right else f'<path d="M{x_edge:.1f} {ly - 6:.1f}l-12 6l12 6z" fill="{col}"/>'
    s += ferrule(x, y, sd, col, mark_t)
    if label: s += f'<text x="{x_edge + (8 if right else -16):.1f}" y="{ly + 4.5 + lab_dy:.1f}" font-size="13" text-anchor="{"start" if right else "end"}" fill="#333">{esc(label)}</text>'
    return s

# ================= ЛИСТ 2б: автоматика =================
RELAYS = [  # (реле, общий COM, автомат, фаза, [(канал, нагрузка)])
    ('R1', 'COM1', 'QF51', 'B', [('K1', 'люстра, малый зал'), ('K2', 'люстра, большой зал'), ('K3', 'люстра у входа')]),
    ('R1', 'COM2', 'QF52', 'C', [('K4', 'трек Flarity (БП)'), ('K5', 'вывеска'), ('K6', 'гирлянда')]),
    ('R2', 'COM1', 'QF53', 'A', [('K1', 'подвесы Mound, гр. 1'), ('K2', 'подвесы Mound, гр. 2'), ('K3', 'подвесы Mound, гр. 3')]),
    ('R2', 'COM2', 'QF54', 'B', [('K4', 'бра, переход'), ('K5', 'бра, колонны'), ('K6', 'ступеньки')]),
    ('R3', 'COM1', 'QF55', 'C', [('K1', 'неон за панелью'), ('K2', 'зеркало, с/у'), ('K3', 'свет, с/у')]),
    ('R3', 'COM2', 'QF56', 'A', [('K4', 'свет, кладовая')]),
]
SWITCHES = [('1', 'кухня 1'), ('2', 'кухня 2'), ('3', 'бар 1'), ('4', 'бар + вход, гр. 1'), ('5', 'бар + вход, гр. 2'), ('6', 'вход 1'), ('7', 'вход 2'), ('8', 'резерв')]

def sheet2b(need=None):
    global PT
    PT = 1.04; _SYM.clear(); sh = Sheet()
    GREEN = {'#d9d9d9': '#a5d6a7', '#bfbfbf': '#81c784', '#a6a6a6': '#66bb6a', '#ffffff': '#e8f5e9'}
    rails = {}
    pe = [nbar('PE1', 'PE'), nbar('PE2', 'PE')]
    for d in pe: d.sid = fig('ekf_blk_s.svg', tint=GREEN)
    rails[1] = pe
    nch = sum(len(c) for *_, c in RELAYS)
    x1 = [term(f'X1:{i}', str(i)) for i in range(1, nch + len(SWITCHES) + 2)]
    nb = dblock('N1', 'N', 'N1'); nb.slot_before = True
    rails[2] = x1 + [nb]
    u = [psu('U1', '480'), psu('U2', '480'), psu('U3', '480')]
    rails[3] = u
    D = [wb(f'D{i}', 'led') for i in range(1, 7)]; R = [wb(f'R{i}', 'mr6c') for i in range(1, 4)]
    R[0].slot_before = True
    rails[4] = D + R
    x3 = [term(f'X3:{i}', str(i)) for i in range(1, 5)]
    w7 = wb('WB7', 'wb7'); m1 = wb('M1', 'mcm8'); r4 = wb('R4', 'mr6c'); ups = wb('UPS', 'ups'); u4 = psu('U4', '75')
    w7.slot_before = True; ups.slot_before = True
    rails[5] = x3 + [w7, m1, r4, ups, u4]
    T_ = {d.tag: d for r in rails.values() for d in r}
    order = [1, 2, 3, 4, 5]
    X0 = 300; LX = 230
    ry, slots, gaps, gap_of, xmax = layout(rails, order, X0, 190, H - 90, lx=LX, need=need)
    rx0, rx1 = X0 - 40, xmax + 230
    router = Router(gaps, (X0 + LX - 26, 7), (xmax + 30, 7)); router.mid = 0; router.m_top = 60; router.m_bot = 56; router.g0_top = 40
    router.rail_ext = [(min(d.x for d in rails[r]), max(d.x + d.w for d in rails[r])) for r in order]
    router.slot_for = make_slot_for(slots)
    railc = [ry[r][0] + ry[r][1] / 2 for r in order]
    body = rack(rx0, rx1, 160, gaps[-1][1] - 30, railc)
    ext = ''; XE = rx1 + 4
    # --- 230 В с листа 2а — справа (сторона силовых) ---
    for i, (q, ph) in enumerate([('QF10', 'A'), ('QF11', 'B'), ('QF12', 'C')]):
        ext += ext_wire(router, gap_of(u[i].t('L')[1], 'bot'), XE, u[i].t('L'), WC[ph], q, f'{q} (л. 2а) → U{i + 1}', right=True)
    ext += ext_wire(router, gap_of(u4.t('L')[1], 'bot'), XE, u4.t('L'), WC['A'], 'QF50', 'QF50 (л. 2а) → U4', right=True)
    ext += ext_wire(router, gap_of(nb.t('IN')[1], 'top'), XE, nb.t('IN'), WC['N'], 'N', 'N от XN3 (л. 2а)', right=True)
    ext += ext_wire(router, 0, XE, pe[0].t('IN'), WC['PE'], 'PE', 'PE от XPE1 (л. 2а)', right=True)
    for i, d in enumerate(u):
        sh.wire(nb.t(['o5', 'o6', 'o7'][i]), d.t('N'), WC['N'], 'N', 'N')
    sh.wire(nb.t('o4'), u4.t('N'), WC['N'], 'N', 'N')
    for i, d in enumerate(u + [u4]):
        sh.wire(d.t('PE'), pe[i // 2].t(['o1', 'o3'][i % 2]), WC['PE'], 'PE', 'PE', width=2.6)
    sh.wire(pe[0].t('i3'), pe[1].t('IN'), WC['PE'], 'PE', 'PE')
    # --- 24 В лент: U1→D1,D2; U2→D3,D4; U3→D5,D6 (справа, силовые) ---
    for i in range(3):
        for j, dd in enumerate(D[2 * i: 2 * i + 2]):
            sh.wire(u[i].t('+V' if j == 0 else '+V2'), dd.t('V+'), WC['24'], f'+U{i + 1}', '+24', width=3.4, via='R')
            sh.wire(u[i].t('-V' if j == 0 else '-V2'), dd.t('GND'), WC['0V'], f'-U{i + 1}', '0V', width=3.4, via='R')
    # --- питание автоматики: U4 → UPS → WB7 ---
    sh.wire(u4.t('+V'), ups.t('Vin'), WC['24'], '+24', '+24'); sh.wire(u4.t('-V'), ups.t('GND'), WC['0V'], '0V', '0V')
    sh.wire(ups.t('Vout'), w7.t('V1+'), WC['24'], '+24', '+24'); sh.wire(ups.t('GND2'), w7.t('GND'), WC['0V'], '0V', '0V')
    # --- RS-485-1 шлейфом по ЛЕВОЙ стороне: WB7 → M1 → R4 → R3 → R2 → R1 → D6 … D1 ---
    chain = [w7, m1, r4] + R[::-1] + D[::-1]
    pins = lambda d: (['Vout1', 'GND1', 'A', 'B'] if d is w7 else ['V+', 'GND', 'A', 'B'])
    for a_, b_ in zip(chain, chain[1:]):
        pa, pb = pins(a_), pins(b_)
        for k, (nm, col) in enumerate(zip(['V+', 'GND', 'A', 'B'], [WC['24'], WC['0V'], WC['RA'], '#bdbdbd'])):
            if b_ in D and nm == 'V+': continue
            if b_ in D and nm == 'GND' and a_ in D: continue
            sh.wire(a_.t(pa[k]), b_.t(pb[k]), col, '', '', width=2.0, via='L')
    # --- RS-485-2: датчики WB-MSW — через клеммы X3 (слева) ---
    for i, (nm, col) in enumerate(zip(['Vout2', 'GND2', 'AL', 'BH'], [WC['24'], WC['0V'], WC['RA'], '#bdbdbd'])):
        sh.wire(w7.t(nm), x3[i].t('b'), col, '', '', width=2.0, via='L')
        sh.stub(x3[i].t('a'), col, ['+24', 'GND', 'A', 'B'][i], 'к WB-MSW' if i == 0 else '')
    # --- реле: COM ← автоматы освещения (л. 2а), K → клеммы X1 → нагрузки ---
    gR = gap_of(R[0].t('K1')[1], 'top'); n = 0
    for rr, com, q, ph, chs in RELAYS:
        dv = T_[rr]
        ext += ext_wire(router, gR, XE, dv.t(com), WC[ph], q, f'{q} (л. 2а) → {rr}.{com}', width=2.6, right=True)
        for k, name in chs:
            sh.wire(dv.t(k), x1[n].t('b'), WC[ph], f'{rr}.{k}', f'{rr}.{k}', width=2.6, via='R')
            sh.stub(x1[n].t('a'), WC[ph], f'{rr}.{k}', name); n += 1
    # --- WB-MCM8: выключатели через X1 (сигнальные — слева) ---
    for i, (inp, nm) in enumerate(SWITCHES):
        sh.wire(m1.t(inp), x1[n + i].t('b'), WC['SIG'], f'M1.{inp}', f'IN{inp}', width=1.8, via='L')
        sh.stub(x1[n + i].t('a'), WC['SIG'], f'IN{inp}', nm)
    ng = n + len(SWITCHES)
    sh.wire(m1.t('iG1'), x1[ng].t('b'), WC['0V'], 'iGND', 'iGND', width=1.8, via='L'); sh.stub(x1[ng].t('a'), WC['0V'], 'iGND', 'общий выключателей')
    # --- WB-LED → ленты MIX (вверх из шкафа) ---
    for i, dd in enumerate(D):
        sh.stub(dd.t('+'), WC['24'], f'+D{i + 1}')
        for ch in '1234': sh.stub(dd.t(ch), '#ff9800' if ch in '13' else '#4fc3f7', f'D{i + 1}.{ch}')
    # --- отрисовка ---
    w_s, f_s = render_wires(sh, router, gap_of); LAST['need'] = dict(router.need); LAST['over'] = getattr(router, 'overflow', 0)
    devs = ''.join(d.svg() for r in rails.values() for d in r)
    for i, r in enumerate(order):
        body += f'<text x="{X0 - 70}" y="{railc[i] + 7:.0f}" font-size="19" fill="#555" text-anchor="end">Рейка {r}</text>'
    yl = gaps[0][0] + 16
    body += f'<text x="{rx0 + 60}" y="{yl}" font-size="19" font-weight="bold" fill="#f9a825">◀ RS-485, 24 В модулей, выключатели — левая сторона</text>'
    body += f'<text x="{rx1 - 60}" y="{yl}" font-size="19" font-weight="bold" fill="#c62828" text-anchor="end">230 В и питание лент — правая сторона ▶</text>'
    body += devs + w_s + ext + f_s
    tx = rx1 + 240
    rows = [(['+24 / 0V', 'питание 24 В (U1–U4, WB-UPS)', 'красный / чёрный'], '#ffebee'), (['A / B', 'RS-485 (шлейф: V+, GND, A, B)', 'жёлтый / белый'], '#fffde7'),
            (['IN1–IN8', 'входы WB-MCM8 ← клавишные выключатели', 'фиолетовый'], '#f3e5f5'), (['D*.1…4', 'выходы WB-LED → ленты MIX (WW / CW)', 'оранжевый / голубой'], '#fff3e0'),
            (['R*.K*', 'выходы реле 230 В → светильники', 'цвет фазы'], '#eeeeee')]
    cw = [('Маркер', 190), ('Цепь', 700), ('Цвет', 300)]
    tb, ye = table(tx, 226, cw, rows, fs=22, rh=35)
    body += f'<text x="{tx}" y="208" font-size="28" font-weight="bold">Цепи автоматики</text>' + tb
    rows2 = []; n = 0
    for rr, com, q, ph, chs in RELAYS:
        for k, name in chs:
            rows2.append(([q, f'{rr}.{com}', f'{rr}.{k}', f'X1:{n + 1}', name], CS.PHF[ph])); n += 1
    rows2.append((['—', '—', 'R3.K5–K6, R4', '—', 'резерв'], '#ffffff'))
    for i, (inp, nm) in enumerate(SWITCHES): rows2.append((['—', 'M1', f'IN{inp}', f'X1:{n + i + 1}', 'выключатель: ' + nm], '#f3e5f5'))
    tb2, ye2 = table(tx, ye + 64, [('Автомат', 135), ('Общий', 150), ('Канал', 200), ('Клемма', 135), ('Нагрузка / вход', 570)], rows2, fs=22, rh=35)
    body += f'<text x="{tx}" y="{ye + 48}" font-size="28" font-weight="bold">Реле и входы → клеммник X1</text>' + tb2
    note, _ = CS.notes_box(tx, ye2 + 70, W - tx - 80, 'Примечания', [
        'Линии RS-485 не вести рядом с силовыми кабелями: разделить пучки по разным сторонам шкафа. На схеме RS-485, питание модулей 24 В и провода выключателей проложены по левой стороне, а провода 230 В и питание лент — по правой. Ввод кабелей RS-485 выполнить с противоположной стороны от вводного кабеля и трёхфазных выводов.',
        'Шлейф RS-485-1 вести последовательно: WB7 → M1 → R4 → R3 → R2 → R1 → D6 … D1, без ответвлений «звездой». На последнем устройстве линии (D1) установить терминатор 120 Ом. Модули реле и WB-MCM8 питаются 24 В по этому же шлейфу от WB-UPS; к диммерам WB-LED провод V+ шлейфа не подключать, так как они питаются от своих блоков.',
        'К датчикам WB-MSW подвести отдельную линию кабеля данных RS-485-2. Линии A/B вести кабелем витая пара Cat6 F/UTP или аналогом. Линии питания (24+, GND) вне щита вести кабелем КПСнг(А)-FRLS 1×2×0,75.',
        'Линии питания для светодиодной подсветки 24+ и 24− CV вести кабелем КГВВнг(А)-LS 2×1,5 или негорючим аналогом, если не указано иное. Сечение кабеля для светодиодной ленты рассчитать, опираясь на фактическую мощность отрезка, и согласовать с инженером.',
        'Каждый блок питания NDR-480-24 питает два диммера WB-LED. Минус блока и GND шины RS-485 объединяются через клемму GND диммера — так и должно быть, разъединять их не нужно.',
        'У WB-MR6C v.2 каналы K1–K3 подключены к общей клемме COM1, а K4–K6 — к COM2. Поэтому каждый автомат освещения питает тройку каналов одного реле (QF51 → R1.COM1, QF52 → R1.COM2 и далее по таблице). Реле R4 и каналы R3.K5–K6 оставлены в резерве.',
        'Проходные выключатели бара и входа подключить параллельно на один вход WB-MCM8 (IN4, IN5), общий провод — на клемму iGND через X1. Напряжение 230 В на входы WB-MCM8 не подавать: модуль рассчитан только на сухие контакты.'], fs=24)
    body += note
    defs = ''.join(v[0] for v in _SYM.values())
    return frame(body, 'Лист 2б. Монтажная схема щита — автоматика Wiren Board', 'Рейки 1–5: шина PE, клеммник X1, БП Mean Well, WB-LED, WB-MR6C, WB7, WB-UPS, WB-MCM8; провода, наконечники, маркировка', 3, 5, defs)

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    for name, fn in [('2a', sheet2a), ('2b', sheet2b)]:
        svg = fn(); need = LAST['need']
        for _ in range(3):                      # промежутки по числу нужных полос → перерисовать
            svg = fn(need); need = {g: max(need.get(g, 0), v) for g, v in LAST['need'].items()}
            if not LAST['over']: break
        print(name, 'перегрузка полос:', LAST['over'])
        open(os.path.join(out, f'cafe-{name}.svg'), 'w').write(svg)
    print('ok')
