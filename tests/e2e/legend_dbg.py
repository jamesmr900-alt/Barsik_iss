"""Отладка легенды листа: какая шапка выбрана, какие строки легенды найдены.
  python3 tests/e2e/legend_dbg.py <pdf> <лист>"""
import asyncio, sys, json
from playwright.async_api import async_playwright
PDF, PAGE = sys.argv[1], sys.argv[2]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 1500, 'height': 1000})
        await pg.goto('http://localhost:8790/tools.html#drw'); await pg.wait_for_function('window.DRAWING && window.VOLTUM && VOLTUM.catalog', timeout=30000)
        await pg.evaluate("localStorage.setItem('maytoni_help_v1', JSON.stringify({off:true}))")
        await pg.set_input_files('#dPdf', PDF)
        await pg.wait_for_function("/Листов:|Не удалось/.test(document.querySelector('#dMsg').textContent)", timeout=300000)
        await pg.select_option('#dPage', PAGE); await pg.click('#dOpen')
        await pg.wait_for_function("/Лист \\d+:|Не удалось/.test(document.querySelector('#dMsg').textContent)", timeout=300000)
        print(await pg.inner_text('#dMsg'))
        r = await pg.evaluate("""()=>{const st=DRAWING.st, W=st.cv.width, lg=SYM.legendRows(st.items,W);
          const heads=st.items.filter(i=>/условные\\s+обозначени|ведомост|спецификаци|экспликац/i.test(i.s)).map(i=>[i.s,Math.round(i.x),Math.round(i.y)]);
          return {W, H:st.cv.height, head: lg.head&&[lg.head.s,Math.round(lg.head.x),Math.round(lg.head.y)], heads, rows: lg.rows.map(r=>[r.label,Math.round(r.x),Math.round(r.y),r.qty])}}""")
        print(json.dumps(r, ensure_ascii=False, indent=0))
        await b.close()
asyncio.run(main())
