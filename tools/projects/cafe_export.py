#!/usr/bin/env python3
"""Щит кафе — выгрузка после согласования: Visio (.vsdx) + PDF.
python3 tools/projects/cafe_export.py <папка с cafe-*.svg> <out/имя>
Листы 1, 3, 4 — A3; монтажные 2а, 2б — A1 (тот же масштаб текста). Фигуры аппаратов (символы из трафаретов
заказчика) в Visio идут картинками PNG ×4, провода, наконечники, маркеры, таблицы и надписи — фигурами Visio."""
import asyncio, base64, os, re, sys
from playwright.async_api import async_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'vsdx'))
import svg2vsdx

SHEETS = [('1', 'Лист 1. Однолинейная схема', 'A3'), ('2a', 'Лист 2а. Силовая часть', 'A1'), ('2b', 'Лист 2б. Автоматика', 'A1'),
          ('3', 'Лист 3. Автоматизация WB', 'A3'), ('4', 'Лист 4. Таблица групп', 'A3')]

def flat_q(d):
    """квадратичные кривые (скругления углов) → 3 отрезка: svg2vsdx понимает M/L/H/V/A/Z"""
    out, x, y = [], 0.0, 0.0
    for cmd, args in re.findall(r'([MLQZz])([^MLQZz]*)', d):
        v = [float(t) for t in re.findall(r'-?\d+(?:\.\d+)?', args)]
        if cmd == 'M': x, y = v[0], v[1]; out.append(f'M{x:.1f} {y:.1f}')
        elif cmd == 'L':
            for i in range(0, len(v), 2): x, y = v[i], v[i + 1]; out.append(f'L{x:.1f} {y:.1f}')
        elif cmd == 'Q':
            cx, cy, ex, ey = v[:4]
            for t in (1 / 3, 2 / 3, 1):
                px = (1 - t) ** 2 * x + 2 * (1 - t) * t * cx + t * t * ex; py = (1 - t) ** 2 * y + 2 * (1 - t) * t * cy + t * t * ey
                out.append(f'L{px:.1f} {py:.1f}')
            x, y = ex, ey
        else: out.append('Z')
    return ''.join(out)

async def symbols_png(svg, page):
    """<symbol> → PNG (прозрачный фон, ×4)"""
    res = {}
    for sid, vb, inner in re.findall(r'<symbol id="([^"]+)" viewBox="([^"]+)" overflow="hidden">(.*?)</symbol>', svg, re.S):
        x, y, w, h = [float(t) for t in vb.split()]
        W, H = max(int(w * 4 * 0.8), 8), max(int(h * 4 * 0.8), 8)
        await page.set_viewport_size({'width': W, 'height': H})
        await page.set_content(f'<html><body style="margin:0;background:transparent"><svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" width="{W}" height="{H}" preserveAspectRatio="none">{inner}</svg></body></html>')
        await page.wait_for_timeout(150)
        res[sid] = base64.b64encode(await page.screenshot(omit_background=True)).decode()
    return res

def for_visio(svg, pngs):
    i = svg.find('<defs>'); j = svg.find('</defs><rect width=')
    if i >= 0 and j > i: svg = svg[:i] + svg[j + len('</defs>'):]
    svg = re.sub(r'<use href="#([^"]+)" x="([^"]+)" y="([^"]+)" width="([^"]+)" height="([^"]+)"/>',
                 lambda m: f'<image href="data:image/png;base64,{pngs[m.group(1)]}" x="{m.group(2)}" y="{m.group(3)}" width="{m.group(4)}" height="{m.group(5)}" preserveAspectRatio="none"/>', svg)
    svg = re.sub(r' d="([^"]*Q[^"]*)"', lambda m: f' d="{flat_q(m.group(1))}"', svg)
    return svg

async def main(src, out):
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    vsvgs, pdfs = [], []
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page()
        for key, title, fmt in SHEETS:
            svg = open(os.path.join(src, f'cafe-{key}.svg'), encoding='utf-8').read()
            W, H = [float(v) for v in re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg).groups()]
            mm = {'A3': (420, 297), 'A1': (841, 594)}[fmt]
            p2 = await b.new_page(viewport={'width': int(W), 'height': int(H)})
            sv = re.sub(r'<svg ([^>]*?) width="[\d.]+" height="[\d.]+"', lambda m: f'<svg {m.group(1)} style="width:{mm[0]}mm;height:{mm[1]}mm;display:block"', svg, count=1)
            await p2.set_content(f'<html><head><style>@page{{size:{mm[0]}mm {mm[1]}mm;margin:0}}html,body{{margin:0}}</style></head><body>{sv}</body></html>')
            await p2.wait_for_timeout(800)
            pf = f'{out}-{key}.pdf'; await p2.pdf(path=pf, prefer_css_page_size=True, print_background=True); pdfs.append(pf)
            await p2.close()
            pngs = await symbols_png(svg, pg) if '<symbol' in svg else {}
            vf = f'{out}-{key}.visio.svg'; open(vf, 'w', encoding='utf-8').write(for_visio(svg, pngs)); vsvgs.append(vf)
        await b.close()
    res = svg2vsdx.build(out + '.vsdx', vsvgs, os.path.join(ROOT, 'tools/vsdx/base.vssx'), [s[2] for s in SHEETS], ROOT, [s[1] for s in SHEETS])
    print('vsdx:', out + '.vsdx', res)
    from pypdf import PdfWriter
    w = PdfWriter(); [w.append(f) for f in pdfs]; w.write(out + '.pdf'); [os.remove(f) for f in pdfs]; [os.remove(f) for f in vsvgs]
    print('pdf:', out + '.pdf')

if __name__ == '__main__':
    asyncio.run(main(sys.argv[1], sys.argv[2]))
