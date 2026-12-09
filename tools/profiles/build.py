import json,re,os,collections
from openpyxl import Workbook
from openpyxl.styles import Font,Alignment,PatternFill,Border,Side
from openpyxl.drawing.image import Image as XImg
from openpyxl.worksheet.datavalidation import DataValidation
from PIL import Image
R='/home/claude/---/'
cat=json.load(open(R+'data/catalog.json'))
pr=[x for x in json.load(open('prof.json')) if not re.search('для профил|рассеиват|заглуш|креплен|соедин|коннектор|торцев|неон|LNM|подвесов',x.get('n') or '',re.I)]; P=json.load(open('parsed.json'))
def nm(x): return (x.get('n') or '')
def pkey(x):
    n=nm(x); k=[]
    m=re.search(r'ALM(-?)(\d{3,4}[A-Z]?)',n,re.I)
    if m: k.append('alm'+m.group(1)+m.group(2).lower())
    m=re.search(r'(\d{1,2})\s*[x×х]\s*(\d{1,2})(?!\d)',n,re.I)
    if m: k.append(f'{int(m.group(1))}x{int(m.group(2))}')
    f='pdf/'+re.sub("[^A-Za-z0-9._-]","_",x.get('a',''))+'.txt'
    if os.path.exists(f):
        m=re.search(r'ALM-(\d{3,4}[A-Z]?)',open(f).read()[:400])
        if m and 'alm-'+m.group(1).lower() not in k: k.insert(0,'alm-'+m.group(1).lower())
    m=re.search(r'ALM-(3535R)',n)
    if m: k.insert(0,'alm-3535r')
    m=re.search(r'\bD(\d\d)\b',n)
    if m: k.append('d'+m.group(1))
    return k
pool=[x for x in cat if x.get('g')=='Ledstrip' and re.search('для профил',nm(x),re.I)]
def acc(p,rx):
    ks=pkey(p)
    order=sorted(ks,key=lambda k:0 if k.startswith('alm') else 1)
    for k in order:
        t=re.compile(k+'(?![0-9A-Z])',re.I) if k.startswith('alm') or k.startswith('d') else re.compile('(?:^|[^0-9])0*'+k.replace('x',r'\s*x\s*0*')+'(?![0-9])',re.I)
        c=[x for x in pool if re.search(rx,nm(x),re.I) and t.search(nm(x).replace('×','x').replace('х','x'))]
        if c:
            same=[x for x in c if (x.get('col') or '')[:3]==(p.get('col') or '')[:3]]
            return (same or c)[0]
    return None
# описание из инструкции другого цвета того же профиля
bykey=collections.defaultdict(list)
for x in pr:
    if x['a'] in P:
        for k in pkey(x): bykey[k].append(x['a'])
rows=[]
for x in pr:
    a=x['a']; se=x.get('se') or ''; n=nm(x); r=P.get(a); src='инструкция'
    if not r:
        for k in pkey(x):
            if bykey.get(k): r=P[bykey[k][0]]; src=f'инструкция {bykey[k][0]} (тот же профиль)'; break
    if not r: r={}; src='только прайс'
    txt=((r.get('desc') or '')+' '+(r.get('use') or '')+' '+(r.get('mount') or '')+' '+se+' '+n).lower()
    pur=[]; base=[]; fl=''; chk=[]
    hid='скрыт' in se.lower(); over='накладным фланц' in se.lower()
    if 'натяжного' in se.lower():
        pur=['световая линия в потолке']; base=['натяжной','ГКЛ']; fl='скрытый'
    elif 'в пол' in se.lower():
        pur=['ступени'] if 'ступен' in txt else ['другое (в пол)']
        if 'ступен' in txt and 'в пол' in txt and 'ступени' in pur and 'стык' in txt: pur=['ступени','другое (в пол)']
        base=['пол / ступень']; fl='—'
    elif hid:
        fl='скрытый'
        if 'теневой' in txt or 'отраж' in txt: pur=['парящий потолок']; base=['ГКЛ']
        elif 'мебел' in txt: pur=['мебельная','ниша']; base=['мебель']
        else:
            pur=['световая линия в потолке','настенная']; base=['ГКЛ']
            if 'плитк' in txt or 'строительную отделку' in txt: base=['ГКЛ','штукатурка / плитка']
            if 'внутреннего угла' in txt: pur=['ниша','световая линия в потолке']; chk.append('подсветка внутреннего угла — уточнить, куда ставить')
        if 'гибк' in txt or 'изгиб' in txt: pur=['другое (гибкий, радиусные линии)']+pur
        if 'накладн' in txt and 'фланц' in txt and 'скрыт' not in (r.get('mount') or '').lower(): chk.append('в инструкции «с накладным фланцем»')
    elif over:
        fl='накладной'
        if 'мебел' in txt or 'паз' in txt: pur=['мебельная','ниша']; base=['мебель','ГКЛ']
        else: pur=['световая линия в потолке','настенная']; base=['ГКЛ','мебель']
        if 'скрытого монтажа' in n.lower(): chk.append('в названии «скрытого монтажа», в инструкции — накладной фланец')
    elif se.startswith('Накладной-подвес') or se=='Подвесной профиль':
        pur=['другое (подвесной)','настенная']; base=['потолок (подвес)','стена']; fl='—'
    elif se=='Накладной профиль' or 'накладн' in se.lower():
        fl='—'; pur=['закарнизная','мебельная','ниша','настенная']; base=['стена','мебель','карниз']
        if 'угл' in n.lower() or 'угл' in txt: pur=['мебельная','ниша','закарнизная']; base=['угол мебели / ниши','карниз']
    elif 'Радиус' in se or 'Изгиб' in se: pur=['другое (радиусные конструкции)']; base=['стена','потолок']; fl='—'
    elif 'Круглый' in se: pur=['другое (круглый 360°)']; base=['подвес']; fl='—'
    elif 'плинтус' in se.lower(): pur=['другое (световой плинтус)']; base=['пол у стены']; fl='—'
    else: pur=['другое']; base=['—']; fl='—'; chk.append('вид не распознан')
    kit=(r.get('kit') or '').lower()
    ec_in='да' if re.search('заглуш',kit) and 'не входят' not in kit else ('нет' if kit else '?')
    df_in='да' if re.search('рассеиват|экран',kit) else ('нет' if kit else '?')
    ec=acc(x,'заглуш'); mt=acc(x,'креплен')
    if a.startswith('ALM-3535R'):
        ec={'a':'ALM-3535R-EC'}; mt={'a':'ALM-3535R-1MT / 2MT / 3MT / 4MT — по способу монтажа'}; df_in='нет (ALM-3535R-DF отдельно)'
        chk=[c for c in chk if 'заглушки' not in c]+['радиусная система: крепление выбирать по способу монтажа, подвесы ALM-3535R-P-2M/4M']
    if a=='636024': chk.append('в прайсе нет заглушек к 44×41 (ALM-4441) — уточнить у Maytoni')
    mw=r.get('mw') or (str(x.get('mw')) if x.get('mw') else '')
    if src=='только прайс': chk.append('нет инструкции — назначение по виду из прайса')
    if not ec and ec_in!='да': chk.append('заглушки не найдены в прайсе')
    rows.append(dict(a=a,n=n,col=x.get('col',''),p=x.get('p'),st=x.get('st',''),se=se,mount=r.get('mount',''),pur=', '.join(pur),base=', '.join(base),fl=fl,mw=mw,heat=r.get('heat',''),df=df_in,ecin=ec_in,ec=(ec['a'] if ec else ''),mt=(mt['a'] if mt else ''),src=src,chk='; '.join(chk),desc=(r.get('desc') or r.get('use') or '')[:400],l=x.get('l'),wd=x.get('wd'),h=x.get('h')))
json.dump(rows,open('rows.json','w'),ensure_ascii=False,indent=0)
order=['Профиль для натяжного потолка','Встраиваемый со скрытым фланцем профиль','Встраиваемый с накладным фланцем профиль','Накладной профиль','Накладной-подвесной профиль','Подвесной профиль','Встраиваемый в пол профиль','Световой плинтус']
rows.sort(key=lambda r:(order.index(r['se']) if r['se'] in order else 99, r['se'], r['a']))
wb=Workbook(); ws=wb.active; ws.title='Профили'
hdr=['Фото','Артикул','Наименование','Цвет','Цена, ₽','Статус','Вид по прайсу','Монтаж (инструкция)','Назначение — черновик','Основание','Фланец','Ширина ленты до, мм','Тепло, Вт/м','Рассеиватель в комплекте','Заглушки в комплекте','Заглушки (артикул)','Крепления (артикул)','Источник','Что проверить','Описание из инструкции','✔ Верно / исправить']
ws.append(hdr)
f=Font(name='Arial',size=10); fb=Font(name='Arial',size=10,bold=True,color='FFFFFF')
for c in ws[1]: c.font=fb; c.fill=PatternFill('solid',fgColor='333333'); c.alignment=Alignment(wrap_text=True,vertical='center')
os.makedirs('png',exist_ok=True)
for i,r in enumerate(rows,start=2):
    ws.append(['',r['a'],r['n'],r['col'],r['p'],r['st'],r['se'],r['mount'],r['pur'],r['base'],r['fl'],r['mw'],r['heat'],r['df'],r['ecin'],r['ec'],r['mt'],r['src'],r['chk'],r['desc'],''])
    ws.row_dimensions[i].height=62
    for c in ws[i]: c.font=f; c.alignment=Alignment(wrap_text=True,vertical='top')
    for col in (9,10,11): ws.cell(i,col).fill=PatternFill('solid',fgColor='FFF2CC')
    if r['chk']: ws.cell(i,19).font=Font(name='Arial',size=10,color='C00000')
    ws.cell(i,21).fill=PatternFill('solid',fgColor='E2EFDA')
    ph=R+'data/ph/'+r['a']+'.webp'
    if not os.path.exists(ph): ph=R+'data/img/'+r['a']+'.webp'
    if os.path.exists(ph):
        try:
            im=Image.open(ph).convert('RGB'); im.thumbnail((78,78)); pp=f'png/{re.sub("[^A-Za-z0-9._-]","_",r["a"])}.png'; im.save(pp)
            xi=XImg(pp); ws.add_image(xi,f'A{i}')
        except Exception as e: pass
for col,w in zip('ABCDEFGHIJKLMNOPQRSTU',[12,16,40,10,9,10,22,20,28,20,11,10,9,11,11,14,14,18,30,60,18]): ws.column_dimensions[col].width=w
ws.freeze_panes='C2'; ws.auto_filter.ref=f'A1:U{len(rows)+1}'
# легенда
lg=wb.create_sheet('Как проверять',0)
for t in ['Таблица назначений профилей — черновик для проверки (09.12.2026)',
 '',
 'Жёлтые столбцы — мой черновик: «Назначение», «Основание», «Фланец». Их проверьте и исправьте прямо в ячейках.',
 'Зелёный столбец «✔ Верно / исправить» — поставьте «✔», если строка верна, или напишите, что не так (например: «парящий потолок, ГКЛ»).',
 'Красный текст в «Что проверить» — где я не уверен: противоречие названия и инструкции, нет инструкции, не нашлись заглушки.',
 '',
 'Назначения: световая линия в потолке, парящий потолок, закарнизная, ниша, настенная, мебельная, ступени, другое (…).',
 'Основание: натяжной, ГКЛ, мебель, стена, карниз, пол / ступень, штукатурка / плитка, потолок (подвес).',
 'Фланец: скрытый — под шпаклёвку, алюминия не видно; накладной — фланец ложится на поверхность; «—» — профиль не встраивается.',
 'Толщина ГКЛ 9,5 / 12,5 мм в инструкциях профилей не указана — профили скрытого монтажа ставятся под шпаклёвку при любой толщине. Если это не так для каких-то профилей — отметьте.',
 '',
 'Источник: «инструкция» — описание и монтаж из инструкции Maytoni (медиабанк); «инструкция … (тот же профиль)» — взята у того же профиля другого цвета; «только прайс» — инструкции нет, назначение по виду из прайса.',
 'Заглушки и крепления подобраны так же, как сейчас подбирает сайт (по коду и размеру профиля в названии).',
 'Строка ALM014S-2M уже отмечена по вашим словам: лента в натяжной потолок. TRA034MP-212S и другие профили для трека в таблицу не входят — ленту в них не предлагаем.']:
    lg.append([t])
lg.column_dimensions['A'].width=150
for c in lg['A']: c.font=Font(name='Arial',size=11); c.alignment=Alignment(wrap_text=True)
lg['A1'].font=Font(name='Arial',size=13,bold=True)
# сводка
sv=wb.create_sheet('Сводка')
sv.append(['Вид по прайсу','Всего','С инструкцией','Есть что проверить'])
for se,g in collections.Counter(r['se'] for r in rows).most_common():
    rr=[r for r in rows if r['se']==se]
    sv.append([se,len(rr),sum(1 for r in rr if r['src']!='только прайс'),sum(1 for r in rr if r['chk'])])
sv.append(['Итого',len(rows),sum(1 for r in rows if r['src']!='только прайс'),sum(1 for r in rows if r['chk'])])
for row in sv.iter_rows():
    for c in row: c.font=Font(name='Arial',size=10,bold=(c.row==1 or c.row==sv.max_row))
sv.column_dimensions['A'].width=42
wb.save('Профили_назначения_черновик.xlsx')
print(len(rows), sum(1 for r in rows if r['src']=='только прайс'), sum(1 for r in rows if r['chk']))
print(collections.Counter(r['pur'] for r in rows).most_common(20))
