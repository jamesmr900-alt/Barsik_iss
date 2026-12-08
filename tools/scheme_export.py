#!/usr/bin/env python3
"""Схема по спецификации draw_scheme → предпросмотр (PNG/SVG) и, после согласования, Visio (.vsdx) + PDF.

python3 tools/scheme_export.py spec.json out/имя            # предпросмотр: out/имя-1.png, -1.svg …
python3 tools/scheme_export.py spec.json out/имя --final    # + out/имя.vsdx и out/имя.pdf

Нужен локальный сервер сайта: (timeout 590 python3 -m http.server 8790 &) из корня репозитория.
Порядок работы с заказчиком: сначала PNG листов в правой панели на согласование, правки → снова предпросмотр,
после «согласовано» — .vsdx и PDF."""
import asyncio, json, sys, os, re
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'vsdx'))
import svg2vsdx

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

async def main(spec_path, out, final, port):
    spec = json.load(open(spec_path, encoding='utf-8'))
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 1400, 'height': 900})
        await pg.goto(f'http://localhost:{port}/index.html'); await pg.wait_for_function('window.MT_SCHEME && window.MT && MT.get && MT.get("721019")', timeout=60000)
        await pg.wait_for_timeout(500)
        r = await pg.evaluate('async s => { await MT_SCHEME.preload(s); const r = MT_SCHEME.render(s); return { errors: r.errors, sheets: r.sheets.map(x => ({ title: x.title, svg: x.svg })) } }', spec)
        if r['errors']: print('ОШИБКИ:', *r['errors'], sep='\n  ')
        svgs, pdfs = [], []
        for i, sh in enumerate(r['sheets'], 1):
            svg = sh['svg']; f = f'{out}-{i}.svg'; open(f, 'w', encoding='utf-8').write(svg); svgs.append(f)
            W, H = [float(v) for v in re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg).groups()]
            p2 = await b.new_page(viewport={'width': int(W), 'height': int(H)})
            await p2.goto(f'http://localhost:{port}/index.html'); await p2.set_content(f'<html><head><base href="http://localhost:{port}/"><style>@page{{size:{W}px {H}px;margin:0}}body{{margin:0}}</style></head><body>{svg}</body></html>')
            await p2.wait_for_timeout(700); await p2.screenshot(path=f'{out}-{i}.png')
            if final: pf = f'{out}-{i}.pdf'; await p2.pdf(path=pf, width=f'{W}px', height=f'{H}px', print_background=True); pdfs.append(pf)
            await p2.close()
        await b.close()
    print('листы:', ', '.join(f'{out}-{i}.png' for i in range(1, len(svgs) + 1)))
    if final:
        res = svg2vsdx.build(out + '.vsdx', svgs, os.path.join(ROOT, 'tools/vsdx/base.vssx'), 'A3', ROOT, [s['title'] for s in r['sheets']])
        print('vsdx:', out + '.vsdx', res)
        try:
            from pypdf import PdfWriter
            w = PdfWriter(); [w.append(f) for f in pdfs]; w.write(out + '.pdf'); [os.remove(f) for f in pdfs]; print('pdf:', out + '.pdf')
        except Exception as e: print('pdf по листам:', pdfs, e)

if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    asyncio.run(main(a[0], a[1], '--final' in sys.argv, os.environ.get('PORT', '8790')))
