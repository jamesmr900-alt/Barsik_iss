#!/usr/bin/env python3
"""SVG листов схемы (MT_SCHEME.render) → Visio .vsdx: каждая линия, фигура, надпись и картинка — отдельная редактируемая фигура Visio.

python3 tools/vsdx/svg2vsdx.py out.vsdx sheet1.svg [sheet2.svg …] [--base Figury.vssx] [--page A3|A4] [--root <папка сайта>]

База документа (стили, шрифты, мастер-фигуры заказчика) берётся из трафарета .vssx, сохранённого Visio (по умолчанию
tools/vsdx/base.vssx); тип документа меняется на «рисунок», листы добавляются. Картинки (лицевые панели, фото) — PNG/JPEG
(webp конвертируется), путь href — относительно --root. Поддерживается подмножество SVG, которое выдаёт scheme.js:
rect, circle, path (M L H V A Z), text (anchor, bold, italic, rotate), image, g.
"""
import sys, os, re, io, math, zipfile, base64, argparse, html
import xml.etree.ElementTree as ET
from PIL import Image

NS = '{http://www.w3.org/2000/svg}'
XL = '{http://www.w3.org/1999/xlink}'
PAGES = {'A1': (33.1102, 23.3858), 'A2': (23.3858, 16.5354), 'A3': (16.5354, 11.6929), 'A4': (11.6929, 8.2677)}
VNS = "xmlns='http://schemas.microsoft.com/office/visio/2012/main' xmlns:r='http://schemas.openxmlformats.org/officeDocument/2006/relationships' xml:space='preserve'"

def q(s): return html.escape(str(s), quote=True)
def f(v): return ('%.6f' % v).rstrip('0').rstrip('.') if abs(v) > 1e-9 else '0'

def col(c, default=None):
    if not c or c == 'none': return default
    c = c.strip()
    if c.startswith('url('): return '#FFE082'
    if re.fullmatch(r'#[0-9a-fA-F]{3}', c): c = '#' + ''.join(ch * 2 for ch in c[1:])
    named = {'white': '#FFFFFF', 'black': '#000000', 'red': '#FF0000', 'green': '#008000', 'blue': '#0000FF', 'gray': '#808080', 'grey': '#808080'}
    return named.get(c.lower(), c.upper() if c.startswith('#') else default)

def path_tokens(d):
    for m in re.finditer(r'([MLHVAZmlhvaz])|(-?\d*\.?\d+(?:e-?\d+)?)', d):
        yield m.group(1) or float(m.group(2))

def parse_path(d):
    """→ список подпутей [(cmd, args)] в абсолютных координатах: M x y / L x y / A r large sweep x y / Z"""
    toks = list(path_tokens(d)); i = 0; cmd = None; x = y = 0; sx = sy = 0; out = []
    def num():
        nonlocal i; v = toks[i]; i += 1; return v
    while i < len(toks):
        t = toks[i]
        if isinstance(t, str): cmd = t; i += 1
        if cmd in 'Zz': out.append(('Z',)); x, y = sx, sy; continue
        if cmd in 'Mm':
            nx, ny = num(), num()
            if cmd == 'm': nx += x; ny += y
            x, y = nx, ny; sx, sy = x, y; out.append(('M', x, y)); cmd = 'L' if cmd == 'M' else 'l'
        elif cmd in 'Ll':
            nx, ny = num(), num()
            if cmd == 'l': nx += x; ny += y
            x, y = nx, ny; out.append(('L', x, y))
        elif cmd in 'Hh':
            nx = num(); x = nx + (x if cmd == 'h' else 0); out.append(('L', x, y))
        elif cmd in 'Vv':
            ny = num(); y = ny + (y if cmd == 'v' else 0); out.append(('L', x, y))
        elif cmd in 'Aa':
            rx, ry, rot, large, sweep, nx, ny = [num() for _ in range(7)]
            if cmd == 'a': nx += x; ny += y
            out.append(('A', (rx + ry) / 2, int(large), int(sweep), x, y, nx, ny)); x, y = nx, ny
        else: i += 1
    return out

class Page:
    def __init__(s, W, H, pw, ph):
        s.k = min((pw - 0.4) / W, (ph - 0.4) / H); s.ox = (pw - W * s.k) / 2; s.oy = (ph - H * s.k) / 2; s.pw, s.ph = pw, ph
        s.shapes = []; s.id = 0; s.rels = []
        s.devs = {}; s.buses = {}; s.wires = []; s.wslot = None   # приклейка проводов: устройство → (id группы, {клемма: № точки}), шина → (id, [x отводов])
    def X(s, x): return s.ox + x * s.k
    def Y(s, y): return s.ph - (s.oy + y * s.k)
    def nid(s): s.id += 1; return s.id

def style_of(el, inh):
    st = dict(inh)
    for k in ('stroke', 'fill', 'stroke-width', 'stroke-dasharray', 'font-size', 'font-weight', 'font-style', 'text-anchor', 'font-family'):
        if el.get(k) is not None: st[k] = el.get(k)
    if el.get('style'):
        for kv in el.get('style').split(';'):
            if ':' in kv: a, b = kv.split(':', 1); st[a.strip()] = b.strip()
    return st

def line_cells(pg, st, default_stroke=None):
    c = col(st.get('stroke'), default_stroke); cells = []
    if not c: return "<Cell N='LinePattern' V='0'/>", False
    w = float(st.get('stroke-width', 1) or 1) * pg.k
    cells.append(f"<Cell N='LineColor' V='{c}'/><Cell N='LineWeight' V='{f(w)}' U='PT'/>")
    cells.append(f"<Cell N='LinePattern' V='{2 if st.get('stroke-dasharray') else 1}'/>")
    return ''.join(cells), True

def fill_cells(st):
    c = col(st.get('fill'), None)
    if not c: return "<Cell N='FillPattern' V='0'/>", False
    return f"<Cell N='FillForegnd' V='{c}'/><Cell N='FillPattern' V='1'/>", True

def geom_shape(pg, rows, bbox, st, closed_fill, name='Линия'):
    x0, y0, x1, y1 = bbox
    W = max((x1 - x0) * pg.k, 0.001); H = max((y1 - y0) * pg.k, 0.001)
    lc, has_line = line_cells(pg, st)
    fc, has_fill = fill_cells(st) if closed_fill else ("<Cell N='FillPattern' V='0'/>", False)
    if not has_line and not has_fill: return
    sid = pg.nid()
    lx = lambda x: (x - x0) * pg.k
    ly = lambda y: (y1 - y) * pg.k
    g = []
    for r in rows:
        if r[0] == 'M': g.append(f"<Row T='MoveTo'><Cell N='X' V='{f(lx(r[1]))}'/><Cell N='Y' V='{f(ly(r[2]))}'/></Row>")
        elif r[0] == 'L': g.append(f"<Row T='LineTo'><Cell N='X' V='{f(lx(r[1]))}'/><Cell N='Y' V='{f(ly(r[2]))}'/></Row>")
        elif r[0] == 'A':
            _, rad, large, sweep, ax, ay, bx, by = r; c = math.hypot(bx - ax, by - ay) / 2
            sag = rad - math.sqrt(max(rad * rad - c * c, 0)) if not large else rad + math.sqrt(max(rad * rad - c * c, 0))
            # SVG sweep=1 — по часовой на экране (ось Y вниз); в Visio (ось Y вверх) это против часовой: дуга выгибается вправо от хода → A < 0
            a = -sag if sweep else sag
            g.append(f"<Row T='ArcTo'><Cell N='X' V='{f(lx(bx))}'/><Cell N='Y' V='{f(ly(by))}'/><Cell N='A' V='{f(a * pg.k)}'/></Row>")
        elif r[0] == 'E':
            _, cx, cy, rr = r
            g.append(f"<Row T='Ellipse'><Cell N='X' V='{f(lx(cx))}'/><Cell N='Y' V='{f(ly(cy))}'/><Cell N='A' V='{f(lx(cx) + rr * pg.k)}'/><Cell N='B' V='{f(ly(cy))}'/><Cell N='C' V='{f(lx(cx))}'/><Cell N='D' V='{f(ly(cy) + rr * pg.k)}'/></Row>")
        elif r[0] == 'Z' and g:
            pass
    g = [r.replace('<Row T=', f"<Row IX='{i + 1}' T=", 1) for i, r in enumerate(g)]
    pg.shapes.append(f"<Shape ID='{sid}' NameU='{name}.{sid}' Name='{name}.{sid}' Type='Shape' LineStyle='3' FillStyle='3' TextStyle='3'>"
                     f"<Cell N='PinX' V='{f(pg.X(x0) + W / 2)}'/><Cell N='PinY' V='{f(pg.Y(y1) + H / 2)}'/><Cell N='Width' V='{f(W)}'/><Cell N='Height' V='{f(H)}'/>"
                     f"<Cell N='LocPinX' V='{f(W / 2)}' F='Width*0.5'/><Cell N='LocPinY' V='{f(H / 2)}' F='Height*0.5'/>{lc}{fc}<Cell N='LineCap' V='1'/>"
                     f"<Section N='Geometry' IX='0'><Cell N='NoFill' V='{0 if has_fill else 1}'/><Cell N='NoLine' V='{0 if has_line else 1}'/><Cell N='NoShow' V='0'/><Cell N='NoSnap' V='0'/>{''.join(g)}</Section></Shape>")

def add_path(pg, d, st):
    segs = parse_path(d)
    if not segs: return
    # подпути по M; замкнутые — с заливкой
    subs, cur = [], []
    for s in segs:
        if s[0] == 'M' and cur: subs.append(cur); cur = []
        cur.append(s)
    if cur: subs.append(cur)
    for sub in subs:
        pts = []; closed = any(s[0] == 'Z' for s in sub); rows = []; start = None
        for s in sub:
            if s[0] == 'M': pts.append(s[1:3]); rows.append(s); start = s[1:3]
            elif s[0] == 'L': pts.append(s[1:3]); rows.append(s)
            elif s[0] == 'A':
                pts.append(s[6:8]); rows.append(s); r = s[1]; mx, my = (s[4] + s[6]) / 2, (s[5] + s[7]) / 2
                pts += [(mx - r, my - r), (mx + r, my + r)]
            elif s[0] == 'Z' and start: rows.append(('L',) + tuple(start))
        if len(pts) < 2: continue
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        geom_shape(pg, rows, (min(xs), min(ys), max(xs), max(ys)), st, closed)

def add_text(pg, el, st):
    txt = ''.join(el.itertext()).strip()
    if not txt: return
    x, y = float(el.get('x', 0)), float(el.get('y', 0)); fs = float(st.get('font-size', 12))
    W = max((len(txt) * 0.66 + 0.6) * fs * pg.k, 0.05); H = fs * 1.35 * pg.k   # с запасом: иначе короткие надписи переносятся
    anchor = st.get('text-anchor', 'start'); lpx = {'start': 0, 'middle': W / 2, 'end': W}.get(anchor, 0)
    ang = 0
    m = re.search(r'rotate\(\s*(-?[\d.]+)', el.get('transform', ''))
    if m: ang = -float(m.group(1)) * math.pi / 180
    c = col(st.get('fill'), '#000000') or '#000000'
    style = (1 if st.get('font-weight') in ('bold', '600', '700') else 0) | (2 if st.get('font-style') == 'italic' else 0)
    sid = pg.nid()
    pg.shapes.append(f"<Shape ID='{sid}' NameU='Текст.{sid}' Name='Текст.{sid}' Type='Shape' LineStyle='3' FillStyle='3' TextStyle='3'>"
                     f"<Cell N='PinX' V='{f(pg.X(x))}'/><Cell N='PinY' V='{f(pg.Y(y))}'/><Cell N='Width' V='{f(W)}'/><Cell N='Height' V='{f(H)}'/>"
                     f"<Cell N='LocPinX' V='{f(lpx)}'/><Cell N='LocPinY' V='{f(H * 0.27)}'/><Cell N='Angle' V='{f(ang)}'/>"
                     f"<Cell N='LinePattern' V='0'/><Cell N='FillPattern' V='0'/><Cell N='LeftMargin' V='0'/><Cell N='RightMargin' V='0'/><Cell N='TopMargin' V='0'/><Cell N='BottomMargin' V='0'/>"
                     f"<Cell N='VerticalAlign' V='1'/>"
                     f"<Section N='Character'><Row IX='0'><Cell N='Color' V='{c}'/><Cell N='Size' V='{f(fs * pg.k)}' U='PT'/><Cell N='Style' V='{style}'/></Row></Section>"
                     f"<Section N='Paragraph'><Row IX='0'><Cell N='HorzAlign' V='{ {'start': 0, 'middle': 1, 'end': 2}.get(anchor, 0) }'/></Row></Section>"
                     f"<Text><cp IX='0'/><pp IX='0'/>{q(txt)}</Text></Shape>")

def img_bytes(href, root):
    if href.startswith('data:'):
        b = base64.b64decode(href.split(',', 1)[1])
    else:
        p = os.path.join(root, href.split('?')[0])
        b = open(p, 'rb').read()
    im = Image.open(io.BytesIO(b))
    out = io.BytesIO()
    if im.mode in ('RGBA', 'LA', 'P'): im.convert('RGBA').save(out, 'PNG'); return out.getvalue(), 'png', im.size
    im.convert('RGB').save(out, 'JPEG', quality=90); return out.getvalue(), 'jpeg', im.size

def add_image(pg, el, root, media):
    href = el.get('href') or el.get(XL + 'href')
    if not href: return
    try: data, ext, (iw, ih) = img_bytes(href, root)
    except Exception as e: print('картинка пропущена:', href[:60], e); return
    x, y, w, h = [float(el.get(k, 0)) for k in ('x', 'y', 'width', 'height')]
    if (el.get('preserveAspectRatio') or '') != 'none' and iw and ih:   # meet — вписать по центру
        s = min(w / iw, h / ih); nw, nh = iw * s, ih * s; x += (w - nw) / 2; y += (h - nh) / 2; w, h = nw, nh
    media.append((data, ext)); rid = 'rId%d' % (len(pg.rels) + 1); pg.rels.append((rid, len(media), ext))
    W, H = w * pg.k, h * pg.k; sid = pg.nid()
    pg.shapes.append(f"<Shape ID='{sid}' NameU='Рисунок.{sid}' Name='Рисунок.{sid}' Type='Foreign' LineStyle='3' FillStyle='3' TextStyle='3'>"
                     f"<Cell N='PinX' V='{f(pg.X(x) + W / 2)}'/><Cell N='PinY' V='{f(pg.Y(y + h) + H / 2)}'/><Cell N='Width' V='{f(W)}'/><Cell N='Height' V='{f(H)}'/>"
                     f"<Cell N='LocPinX' V='{f(W / 2)}' F='Width*0.5'/><Cell N='LocPinY' V='{f(H / 2)}' F='Height*0.5'/>"
                     f"<Cell N='ImgOffsetX' V='0' F='ImgWidth*0'/><Cell N='ImgOffsetY' V='0' F='ImgHeight*0'/><Cell N='ImgWidth' V='{f(W)}' F='Width*1'/><Cell N='ImgHeight' V='{f(H)}' F='Height*1'/>"
                     f"<Cell N='LinePattern' V='0'/><Section N='Geometry' IX='0'><Cell N='NoFill' V='0'/><Cell N='NoLine' V='0'/><Cell N='NoShow' V='0'/><Cell N='NoSnap' V='0'/><Row T='RelMoveTo' IX='1'><Cell N='X' V='0'/><Cell N='Y' V='0'/></Row><Row T='RelLineTo' IX='2'><Cell N='X' V='1'/><Cell N='Y' V='0'/></Row><Row T='RelLineTo' IX='3'><Cell N='X' V='1'/><Cell N='Y' V='1'/></Row><Row T='RelLineTo' IX='4'><Cell N='X' V='0'/><Cell N='Y' V='1'/></Row><Row T='RelLineTo' IX='5'><Cell N='X' V='0'/><Cell N='Y' V='0'/></Row></Section><ForeignData ForeignType='Bitmap' CompressionType='{ 'PNG' if ext == 'png' else 'JPEG' }'><Rel r:id='{rid}'/></ForeignData></Shape>")

def conn_rows(pg, segs, bx, by):
    """строки геометрии провода в координатах от точки начала (дюймы)"""
    g = []
    for r in segs:
        if r[0] == 'M': g.append(f"<Row T='MoveTo'><Cell N='X' V='{f(pg.X(r[1]) - bx)}'/><Cell N='Y' V='{f(pg.Y(r[2]) - by)}'/></Row>")
        elif r[0] == 'L': g.append(f"<Row T='LineTo'><Cell N='X' V='{f(pg.X(r[1]) - bx)}'/><Cell N='Y' V='{f(pg.Y(r[2]) - by)}'/></Row>")
        elif r[0] == 'A':
            _, rad, large, sweep, ax, ay, ex, ey = r; c = math.hypot(ex - ax, ey - ay) / 2
            sag = rad - math.sqrt(max(rad * rad - c * c, 0)) if not large else rad + math.sqrt(max(rad * rad - c * c, 0))
            g.append(f"<Row T='ArcTo'><Cell N='X' V='{f(pg.X(ex) - bx)}'/><Cell N='Y' V='{f(pg.Y(ey) - by)}'/><Cell N='A' V='{f((-sag if sweep else sag) * pg.k)}'/></Row>")
    return [r.replace('<Row T=', f"<Row IX='{i + 1}' T=", 1) for i, r in enumerate(g)]

def glue_ref(pg, ref, x, y):
    """«U1.OUT» / «bus:L» → (id фигуры, № точки подключения с 0) или None"""
    if ref.startswith('bus:'):
        b = pg.buses.get(ref[4:])
        if not b: return None
        sid, taps = b; k = min(range(len(taps)), key=lambda i: abs(taps[i] - x)) if taps else None
        return (sid, k) if k is not None and abs(taps[k] - x) < 3 else None
    dev, _, term = ref.partition('.')
    d = pg.devs.get(dev)
    if not d or term not in d[1]: return None
    return d[0], d[1][term]

def emit_wires(pg):
    out, cx = [], []
    for w in pg.wires:
        segs, st, a, b = w['segs'], w['st'], w['a'], w['b']
        (x0, y0), (x1, y1) = w['p0'], w['p1']
        A, B = glue_ref(pg, a, x0, y0), glue_ref(pg, b, x1, y1)
        bx, by, ex, ey = pg.X(x0), pg.Y(y0), pg.X(x1), pg.Y(y1); W, H = ex - bx, ey - by
        lc, _ = line_cells(pg, st); sid = pg.nid()
        cell = lambda n, v, ref: f"<Cell N='{n}' V='{f(v)}' F='PAR(PNT(Sheet.{ref[0]}!Connections.X{ref[1] + 1},Sheet.{ref[0]}!Connections.Y{ref[1] + 1}))'/>" if ref else f"<Cell N='{n}' V='{f(v)}'/>"
        trig = (f"<Cell N='BegTrigger' V='2' F='_XFTRIGGER(Sheet.{A[0]}!EventXFMod)'/>" if A else '') + (f"<Cell N='EndTrigger' V='2' F='_XFTRIGGER(Sheet.{B[0]}!EventXFMod)'/>" if B else '')
        out.append(f"<Shape ID='{sid}' NameU='Dynamic connector.{sid}' Name='Провод.{sid}' Type='Shape' LineStyle='7' FillStyle='7' TextStyle='7'>"
                   f"<Cell N='PinX' V='{f((bx + ex) / 2)}' F='GUARD((BeginX+EndX)/2)'/><Cell N='PinY' V='{f((by + ey) / 2)}' F='GUARD((BeginY+EndY)/2)'/><Cell N='Width' V='{f(W)}' F='GUARD(EndX-BeginX)'/><Cell N='Height' V='{f(H)}' F='GUARD(EndY-BeginY)'/>"
                   f"<Cell N='LocPinX' V='{f(W / 2)}' F='GUARD(Width*0.5)'/><Cell N='LocPinY' V='{f(H / 2)}' F='GUARD(Height*0.5)'/>"
                   + cell('BeginX', bx, A) + cell('BeginY', by, A) + cell('EndX', ex, B) + cell('EndY', ey, B) + trig +
                   f"<Cell N='ObjType' V='2'/><Cell N='GlueType' V='2'/><Cell N='DynFeedback' V='2'/><Cell N='NoAlignBox' V='1'/><Cell N='ShapeRouteStyle' V='1'/><Cell N='ConLineRouteExt' V='1'/><Cell N='ConFixedCode' V='1'/><Cell N='ConLineJumpCode' V='0'/>"
                   f"{lc}<Cell N='LineCap' V='1'/><Section N='Geometry' IX='0'><Cell N='NoFill' V='1'/><Cell N='NoLine' V='0'/><Cell N='NoShow' V='0'/><Cell N='NoSnap' V='0'/>{''.join(conn_rows(pg, segs, bx, by))}</Section></Shape>")
        if A: cx.append(f"<Connect FromSheet='{sid}' FromCell='BeginX' FromPart='9' ToSheet='{A[0]}' ToCell='Connections.X{A[1] + 1}' ToPart='{100 + A[1]}'/>")
        if B: cx.append(f"<Connect FromSheet='{sid}' FromCell='EndX' FromPart='12' ToSheet='{B[0]}' ToCell='Connections.X{B[1] + 1}' ToPart='{100 + B[1]}'/>")
    pg.cx = cx
    return ''.join(out)

def conn_section(rows):
    return "<Section N='Connection'>" + ''.join(f"<Row IX='{i}'><Cell N='X' V='{f(x)}'/><Cell N='Y' V='{f(y)}'/><Cell N='DirX' V='0'/><Cell N='DirY' V='0'/><Cell N='Type' V='0'/><Cell N='AutoGen' V='0'/></Row>" for i, (x, y) in enumerate(rows)) + "</Section>"

def walk(pg, el, st, root, media):
    tag = el.tag.replace(NS, '')
    st = style_of(el, st)
    if tag in ('defs', 'linearGradient', 'stop', 'title'): return
    if el.get('data-dot'): return                                   # точки на клеммах — в Visio не нужны
    if tag == 'path' and el.get('data-a'):                          # провод → соединительная линия, приклеенная к клеммам
        segs = [x for x in parse_path(el.get('d', '')) if x[0] != 'Z']
        if pg.wslot is None: pg.wslot = len(pg.shapes); pg.shapes.append('@@WIRES@@')
        pts = [(x[1], x[2]) if x[0] in 'ML' else (x[6], x[7]) for x in segs]
        pg.wires.append({'segs': segs, 'st': st, 'a': el.get('data-a'), 'b': el.get('data-b'), 'p0': pts[0], 'p1': pts[-1]}); return
    if tag == 'path' and el.get('data-bus') and not el.get('data-overlay'):   # шина: линия с точками подключения отводов
        n0 = len(pg.shapes); add_path(pg, el.get('d', ''), st)
        if len(pg.shapes) > n0:
            taps = [float(v) for v in (el.get('data-taps') or '').split(',') if v]
            sh = pg.shapes[n0]; sid = int(re.search(r"ID='(\d+)'", sh).group(1))
            px = float(re.search(r"N='PinX' V='([-\d.]+)'", sh).group(1)); py = float(re.search(r"N='PinY' V='([-\d.]+)'", sh).group(1))
            w = float(re.search(r"N='Width' V='([-\d.]+)'", sh).group(1)); h = float(re.search(r"N='Height' V='([-\d.]+)'", sh).group(1))
            yb = pg.Y(float(re.search(r'[\d.]+\s+([\d.]+)', el.get('d')).group(1)))
            rows = [(pg.X(x) - (px - w / 2), yb - (py - h / 2)) for x in taps]
            pg.shapes[n0] = sh.replace("<Section N='Geometry'", conn_section(rows) + "<Section N='Geometry'", 1)
            pg.buses[el.get('data-bus')] = (sid, taps)
        return
    if tag == 'g' and el.get('data-dev'):                           # устройство → группа Visio с точками подключения клемм
        n0 = len(pg.shapes)
        for ch in list(el): walk(pg, ch, st, root, media)
        kids = pg.shapes[n0:]; del pg.shapes[n0:]
        if not kids: return
        x, y, w, h = [float(v) for v in el.get('data-box').split(',')]
        terms = [t.split(':') for t in (el.get('data-terms') or '').split('|') if t]
        xs = [x, x + w] + [float(t[1]) for t in terms]; ys = [y, y + h] + [float(t[2]) for t in terms]
        gx0, gy0 = pg.X(min(xs)), pg.Y(max(ys)); W, H = (max(xs) - min(xs)) * pg.k, (max(ys) - min(ys)) * pg.k
        def shift(sh):
            sh = re.sub(r"(<Cell N='PinX' V=')([-\d.]+)", lambda m: m.group(1) + f(float(m.group(2)) - gx0), sh, count=1)
            return re.sub(r"(<Cell N='PinY' V=')([-\d.]+)", lambda m: m.group(1) + f(float(m.group(2)) - gy0), sh, count=1)
        from urllib.parse import unquote
        gid = pg.nid(); tmap = {unquote(t[0]): i for i, t in enumerate(terms)}
        rows = [(pg.X(float(t[1])) - gx0, pg.Y(float(t[2])) - gy0) for t in terms]
        pg.devs[el.get('data-dev')] = (gid, tmap)
        pg.shapes.append(f"<Shape ID='{gid}' NameU='{q(el.get('data-dev'))}.{gid}' Name='{q(el.get('data-dev'))}' Type='Group' LineStyle='3' FillStyle='3' TextStyle='3'>"
                         f"<Cell N='PinX' V='{f(gx0 + W / 2)}'/><Cell N='PinY' V='{f(gy0 + H / 2)}'/><Cell N='Width' V='{f(W)}'/><Cell N='Height' V='{f(H)}'/><Cell N='LocPinX' V='{f(W / 2)}' F='Width*0.5'/><Cell N='LocPinY' V='{f(H / 2)}' F='Height*0.5'/>"
                         f"{conn_section(rows) if rows else ''}<Shapes>{''.join(shift(k) for k in kids)}</Shapes></Shape>")
        return
    if tag == 'rect':
        x, y, w, h = [float(el.get(k, 0)) for k in ('x', 'y', 'width', 'height')]
        if w > 0 and h > 0: geom_shape(pg, [('M', x, y), ('L', x + w, y), ('L', x + w, y + h), ('L', x, y + h), ('L', x, y)], (x, y, x + w, y + h), st, True, 'Прямоугольник')
    elif tag == 'circle':
        cx, cy, r = float(el.get('cx', 0)), float(el.get('cy', 0)), float(el.get('r', 0))
        if r > 0: geom_shape(pg, [('E', cx, cy, r)], (cx - r, cy - r, cx + r, cy + r), st, True, 'Круг')
    elif tag == 'path': add_path(pg, el.get('d', ''), st)
    elif tag == 'text': add_text(pg, el, st)
    elif tag == 'image': add_image(pg, el, root, media)
    for ch in list(el):
        if tag != 'text': walk(pg, ch, st, root, media)

def build(out, svgs, base, page='A3', root='.', names=None, masters=True, windows=True, raw=None):   # windows.xml обязателен — без него Visio не открывает файл (проверено заказчиком)
    media = []; pages = []
    for i, s in enumerate(svgs):
        r = ET.fromstring(open(s, encoding='utf-8').read() if os.path.exists(s) else s)
        vb = [float(v) for v in r.get('viewBox').split()]
        pw, ph = PAGES[page[i] if isinstance(page, (list, tuple)) else page]   # формат — общий или по листам
        if vb[3] > vb[2] * 1.15: pw, ph = ph, pw   # книжная — только если лист заметно выше ширины
        pg = Page(vb[2], vb[3], pw, ph)
        # белый фон листа не переносим (первый rect на весь лист)
        for ch in list(r):
            if ch.tag == NS + 'rect' and float(ch.get('width', 0)) >= vb[2] - 1 and float(ch.get('height', 0)) >= vb[3] - 1: continue
            walk(pg, ch, {'fill': '#000000'}, root, media)
        if pg.wslot is not None: pg.shapes[pg.wslot] = emit_wires(pg)
        else: pg.cx = []
        pages.append(pg)
    zin = zipfile.ZipFile(base)
    zout = zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED)
    skip = {'visio/pages/pages.xml', 'visio/windows.xml', '[Content_Types].xml', 'visio/_rels/document.xml.rels'}
    for it in zin.infolist():
        if it.filename in skip or it.filename.startswith('visio/pages/'): continue
        if not masters and (it.filename.startswith('visio/masters/') or it.filename.startswith('visio/media/image')): continue
        zout.writestr(it, zin.read(it.filename))
    ct = zin.read('[Content_Types].xml').decode('utf-8')
    ct = ct.replace('application/vnd.ms-visio.stencil.main+xml', 'application/vnd.ms-visio.drawing.main+xml')
    ct = re.sub(r'<Override PartName="/visio/windows.xml"[^>]*/>', '', ct)
    ct = re.sub(r'<Override PartName="/visio/pages/[^"]*"[^>]*/>', '', ct)
    if not masters: ct = re.sub(r'<Override PartName="/visio/masters/[^"]*"[^>]*/>', '', ct)
    if windows: ct = ct.replace('</Types>', '<Override PartName="/visio/windows.xml" ContentType="application/vnd.ms-visio.windows+xml"/></Types>')
    add = '<Override PartName="/visio/pages/pages.xml" ContentType="application/vnd.ms-visio.pages+xml"/>' + ''.join(
        f'<Override PartName="/visio/pages/page{i + 1}.xml" ContentType="application/vnd.ms-visio.page+xml"/>' for i in range(len(pages)))
    for ext, mime in (('png', 'image/png'), ('jpeg', 'image/jpeg')):
        if f'Extension="{ext}"' not in ct: add += f'<Default Extension="{ext}" ContentType="{mime}"/>'
    ct = ct.replace('</Types>', add + '</Types>')
    zout.writestr('[Content_Types].xml', ct)
    dr = zin.read('visio/_rels/document.xml.rels').decode('utf-8')
    dr = re.sub(r'<Relationship [^>]*windows[^>]*/>', '', dr)
    if not masters: dr = re.sub(r'<Relationship [^>]*masters[^>]*/>', '', dr)
    if windows:
        dr = dr.replace('</Relationships>', '<Relationship Id="rId9" Type="http://schemas.microsoft.com/visio/2010/relationships/windows" Target="windows.xml"/></Relationships>')
        zout.writestr('visio/windows.xml', f"<?xml version='1.0' encoding='utf-8' ?><Windows ClientWidth='1600' ClientHeight='900' {VNS}><Window ID='0' WindowType='Drawing' WindowState='1073741824' WindowLeft='0' WindowTop='0' WindowWidth='1600' WindowHeight='900' ContainerType='Page' Page='0' ViewScale='-1' ViewCenterX='0' ViewCenterY='0'><ShowRulers>1</ShowRulers><ShowGrid>1</ShowGrid><ShowPageBreaks>0</ShowPageBreaks><ShowGuides>1</ShowGuides><ShowConnectionPoints>1</ShowConnectionPoints><GlueSettings>9</GlueSettings><SnapSettings>65847</SnapSettings><SnapExtensions>34</SnapExtensions><SnapAngles/><DynamicGridEnabled>1</DynamicGridEnabled><TabSplitterPos>0.5</TabSplitterPos></Window></Windows>")
    zout.writestr('visio/_rels/document.xml.rels', dr)
    pxml = [f"<?xml version='1.0' encoding='utf-8' ?><Pages {VNS}>"]; prel = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">']
    for i, pg in enumerate(pages):
        nm = (names[i] if names and i < len(names) else f'Лист {i + 1}')
        pxml.append(f"<Page ID='{i}' NameU='Page-{i + 1}' Name='{q(nm)}'><PageSheet LineStyle='0' FillStyle='0' TextStyle='0'><Cell N='PageWidth' V='{f(pg.pw)}'/><Cell N='PageHeight' V='{f(pg.ph)}'/>"
                    f"<Cell N='ShdwOffsetX' V='0.1181102362204724'/><Cell N='ShdwOffsetY' V='-0.1181102362204724'/><Cell N='PageScale' V='0.03937007874015748' U='MM'/><Cell N='DrawingScale' V='0.03937007874015748' U='MM'/><Cell N='DrawingSizeType' V='0'/><Cell N='DrawingScaleType' V='0'/><Cell N='InhibitSnap' V='0'/><Cell N='UIVisibility' V='0'/><Cell N='ShdwType' V='0'/><Cell N='DrawingResizeType' V='1'/><Cell N='PrintPageOrientation' V='{2 if pg.pw > pg.ph else 1}'/></PageSheet><Rel r:id='rId{i + 1}'/></Page>")
        prel.append(f'<Relationship Id="rId{i + 1}" Type="http://schemas.microsoft.com/visio/2010/relationships/page" Target="page{i + 1}.xml"/>')
        rs, rc = (raw or {}).get(i, ('', '')); rc = ''.join(pg.cx) + rc
        zout.writestr(f'visio/pages/page{i + 1}.xml', f"<?xml version='1.0' encoding='utf-8' ?><PageContents {VNS}><Shapes>{''.join(pg.shapes)}{rs}</Shapes>{'<Connects>' + rc + '</Connects>' if rc else ''}</PageContents>")
        if pg.rels:
            zout.writestr(f'visio/pages/_rels/page{i + 1}.xml.rels', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                          + ''.join(f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/sch{n}.{ext}"/>' for rid, n, ext in pg.rels) + '</Relationships>')
    pxml.append('</Pages>'); prel.append('</Relationships>')
    zout.writestr('visio/pages/pages.xml', ''.join(pxml)); zout.writestr('visio/pages/_rels/pages.xml.rels', ''.join(prel))
    for n, (data, ext) in enumerate(media, 1): zout.writestr(f'visio/media/sch{n}.{ext}', data)
    zout.close()
    return {'pages': len(pages), 'shapes': [len(p.shapes) for p in pages], 'images': len(media)}

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('svgs', nargs='+')
    ap.add_argument('--base', default=os.path.join(os.path.dirname(__file__), 'base.vssx')); ap.add_argument('--page', default='A3'); ap.add_argument('--root', default='.')
    ap.add_argument('--names', default='')
    a = ap.parse_args()
    print(build(a.out, a.svgs, a.base, a.page, a.root, [n for n in a.names.split('|') if n] or None))
