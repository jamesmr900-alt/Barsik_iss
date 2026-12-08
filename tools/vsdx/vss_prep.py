"""vss→svg pipeline: normalize viewBox, embed EMF/WMF images as SVG (LibreOffice). usage: prep.py in_dir out_dir"""
import os,sys,re,asyncio,json,base64,hashlib,subprocess,glob
from playwright.async_api import async_playwright
D,O=sys.argv[1],sys.argv[2]; os.makedirs(O,exist_ok=True); E=O+'/_emf'; os.makedirs(E,exist_ok=True)
def emb(s):
    blobs={}
    for m in re.finditer(r'data:image/(emf|wmf);base64,([A-Za-z0-9+/=\s]+)',s):
        b=base64.b64decode(re.sub(r'\s','',m.group(2))); h=hashlib.md5(b).hexdigest()[:12]; p=f'{E}/{h}.{m.group(1)}'
        if not os.path.exists(p): open(p,'wb').write(b)
        blobs[m.group(0)]=h
    return blobs
async def main():
    srcs={}
    for f in sorted(os.listdir(D)):
        s=open(os.path.join(D,f),encoding='utf-8',errors='replace').read()
        s=s.replace('<?xml version="1.0" encoding="UTF-8"?>','');s=re.sub(r'<(/?)svg:',r'<\1',s).replace('xmlns:svg=','xmlns=')
        srcs[f]=(s,emb(s))
    todo=[p for p in glob.glob(E+'/*.emf')+glob.glob(E+'/*.wmf') if not os.path.exists(E+'/svg/'+os.path.basename(p).rsplit('.',1)[0]+'.svg')]
    if todo: subprocess.run(['soffice','--headless','--convert-to','svg','--outdir',E+'/svg']+todo,capture_output=True,timeout=500)
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page()
        for q in glob.glob(E+'/svg/*.svg'):
            t=open(q,encoding='utf-8',errors='replace').read()
            if 'data-crop' in t: continue
            t=re.sub(r'<\?xml[^>]*>','',t); t=re.sub(r'<!DOCTYPE[^>]*>','',t)
            await pg.set_content('<html><body>'+t+'</body></html>')
            r=await pg.evaluate('''()=>{const s=document.querySelector('svg');if(!s)return null;let bb=null;
              for(const e of s.querySelectorAll('path,text,rect,polygon,polyline,image,circle,ellipse,line')){if(e.closest('defs,clipPath,mask'))continue;const r=e.getBBox();if(!r.width&&!r.height)continue;
                const st=getComputedStyle(e); 
                const m=e.getCTM(),sm=s.getCTM().inverse().multiply(m);
                const pts=[[r.x,r.y],[r.x+r.width,r.y],[r.x,r.y+r.height],[r.x+r.width,r.y+r.height]].map(([x,y])=>{const p=new DOMPoint(x,y).matrixTransform(sm);return [p.x,p.y]});
                for(const [x,y] of pts){if(!bb)bb=[x,y,x,y];bb=[Math.min(bb[0],x),Math.min(bb[1],y),Math.max(bb[2],x),Math.max(bb[3],y)]}}
              if(!bb)return null;const m=(bb[2]-bb[0])*0.02;s.setAttribute('viewBox',[bb[0]-m,bb[1]-m,bb[2]-bb[0]+2*m,bb[3]-bb[1]+2*m].join(' '));
              s.removeAttribute('width');s.removeAttribute('height');s.setAttribute('data-crop','1');return s.outerHTML}''')
            if r: open(q,'w').write(r)
        for f,(s,blobs) in srcs.items():
            for k,h in blobs.items():
                q=f'{E}/svg/{h}.svg'
                if os.path.exists(q): s=s.replace(k,'data:image/svg+xml;base64,'+base64.b64encode(open(q,'rb').read()).decode())
            await pg.set_content('<html><body>'+s+'</body></html>')
            r=await pg.evaluate('''()=>{const s=document.querySelector('svg');if(!s)return null;const bb=s.getBBox();const m=1;
              s.setAttribute('viewBox',[bb.x-m,bb.y-m,bb.width+2*m,bb.height+2*m].join(' '));s.setAttribute('width',bb.width+2*m);s.setAttribute('height',bb.height+2*m);return s.outerHTML}''')
            if r: open(os.path.join(O,f),'w').write(r)
        await b.close()
asyncio.run(main())
