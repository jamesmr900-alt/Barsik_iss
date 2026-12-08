"""Мозаика кандидатов-модулей последнего прохода findModules (SYM._dbgC): x,y,образец,оценка,запас.
  python3 tests/e2e/mod_mosaic.py <pdf> <лист> <out.png> [size]"""
import asyncio, sys, base64, json
from playwright.async_api import async_playwright
PDF, PAGE, OUT = sys.argv[1], sys.argv[2], sys.argv[3]; SZ = int(sys.argv[4]) if len(sys.argv) > 4 else 18
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 1500, 'height': 1000})
        await pg.goto('http://localhost:8790/tools.html#drw'); await pg.wait_for_function('window.DRAWING && window.VOLTUM && VOLTUM.catalog', timeout=30000)
        await pg.evaluate("localStorage.setItem('maytoni_help_v1', JSON.stringify({off:true}))")
        await pg.set_input_files('#dPdf', PDF)
        await pg.wait_for_function("/Листов:|Не удалось/.test(document.querySelector('#dMsg').textContent)", timeout=300000)
        await pg.select_option('#dPage', PAGE); await pg.click('#dOpen')
        await pg.wait_for_function("/Лист \\d+:|Не удалось/.test(document.querySelector('#dMsg').textContent)", timeout=300000)
        await pg.click('#dFind')
        await pg.wait_for_function("/Найдено значков|Найдено по маркам|не удался/.test(document.querySelector('#dMsg').textContent)", timeout=300000)
        data = await pg.evaluate("""(SZ)=>{const st=DRAWING.st, C=SYM._dbgC||[], n=C.length, c=document.createElement('canvas'); c.width=12*80; c.height=Math.ceil(n/12)*80; const x=c.getContext('2d'); x.fillStyle='#fff'; x.fillRect(0,0,c.width,c.height); x.imageSmoothingEnabled=false;
          C.forEach((d,i)=>{ x.drawImage(st.cv,d[0]-2,d[1]-2,SZ+4,SZ+4,(i%12)*80,Math.floor(i/12)*80,60,60); x.fillStyle=d[3]>=0.65?'green':'red'; x.font='10px sans-serif'; x.fillText(d[2]+' '+d[3]+' '+d[4],(i%12)*80,Math.floor(i/12)*80+72); }); return c.toDataURL('image/png'); }""", SZ)
        open(OUT, 'wb').write(base64.b64decode(data.split(',')[1]))
        print(await pg.evaluate("DRAWING.st.samples.map((s,i)=>i+':'+s.label).join(' | ')"))
        await b.close()
asyncio.run(main())
