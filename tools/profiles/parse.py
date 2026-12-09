import json,re,glob,os
pr=json.load(open('prof.json'))
def norm(s): return re.sub(r'\s+',' ',s).strip()
out={}
for x in pr:
    f='pdf/'+re.sub("[^A-Za-z0-9._-]","_",x['a'])+'.txt'
    if not os.path.exists(f): continue
    t=open(f).read()
    r={}
    m=re.search(r'Тип монтажа\s+(.+?)(?:\n\s*\n|\n(?=\S))',t,re.S); 
    if m: r['mount']=norm(m.group(1))
    m=re.search(r'Рассеиваемая тепловая\s*(?:\n)?\s*([\d.,]+\s*Вт/м)',t); 
    if m: r['heat']=norm(m.group(1))
    m=re.search(r'Максимальная ширина\s*([\d.,]+)\s*мм',t) or re.search(r'Максимальная ширина[^\n]*\n?[^\d]*([\d.,]+)\s*мм',t)
    if m: r['mw']=m.group(1)
    m=re.search(r'Комплектация(.+?)(?:\n\s*\n\s*\n|ОПИСАНИЕ|Применение)',t,re.S)
    if m: r['kit']=norm(m.group(1))
    m=re.search(r'(?:ОПИСАНИЕ|Описание)\s*\n(.+?)(?:\n\s*\n)',t,re.S)
    if m: r['desc']=norm(m.group(1))
    m=re.search(r'Применение\s*\n(.+?)(?:\n\s*\n)',t,re.S)
    if m: r['use']=norm(m.group(1))
    m=re.search(r'Тип монтажа\s+([^\n]+(?:\n\s{20,}[^\n]+)*)',t)
    if m: r['mount']=norm(m.group(1))
    out[x['a']]=r
json.dump(out,open('parsed.json','w'),ensure_ascii=False,indent=0)
print(len(out))
import collections
print(collections.Counter(r.get('mount') for r in out.values()).most_common(40))
print(sum(1 for r in out.values() if r.get('desc') or r.get('use')))
