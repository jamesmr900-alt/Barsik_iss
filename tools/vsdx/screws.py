import re,sys,math
from collections import defaultdict
N=r'-?\d+(?:\.\d+)?(?:e-?\d+)?'
TOK=re.compile(r'([MLAZCQHV])|('+N+')')
def arc_center(x1,y1,r,fa,fs,x2,y2):
    dx,dy=(x2-x1)/2,(y2-y1)/2; d2=dx*dx+dy*dy
    if d2==0: return None
    k=max(r*r/d2-1,0)**0.5
    if fa==fs: k=-k
    # center = mid + k*(-dy, dx)  (y axis down)
    mx,my=(x1+x2)/2,(y1+y2)/2
    return (mx+k*(dy), my-k*(dx)) if False else (mx-k*dy, my+k*dx)
def circles(s):
    out=[]
    for d in re.findall(r'<path d="([^"]+)"',s,re.S):
        if 'A' not in d: continue
        toks=[(a or b) for a,b in TOK.findall(d)]
        i=0;cur=(0,0);cmd=None
        while i<len(toks):
            t=toks[i]
            if t in 'MLAZCQHV': cmd=t;i+=1
            if cmd=='Z': continue
            if cmd in 'ML': cur=(float(toks[i]),float(toks[i+1]));i+=2
            elif cmd=='A':
                rx,ry,rot,fa,fs,x,y=[float(v) for v in toks[i:i+7]];i+=7
                if abs(rx-ry)<0.01*rx:
                    c=arc_center(cur[0],cur[1],rx,int(fa),int(fs),x,y)
                    if c: out.append((round(rx,1),c[0],c[1]))
                cur=(x,y)
            elif cmd=='C': cur=(float(toks[i+4]),float(toks[i+5]));i+=6
            elif cmd=='Q': cur=(float(toks[i+2]),float(toks[i+3]));i+=4
            else: i+=1
    ded=[]
    for r,x,y in out:
        if not any(r==d[0] and abs(x-d[1])<0.3*r and abs(y-d[2])<0.3*r for d in ded): ded.append((r,x,y))
    return ded
def vbox(s): return [float(v) for v in re.search(r'viewBox="([^"]+)"',s).group(1).split()]
if __name__=='__main__':
    for f in sys.argv[1:]:
        s=open(f).read(); vb=vbox(s)
        by=defaultdict(list)
        for r,x,y in circles(s): by[r].append((round((x-vb[0])/vb[2],3),round((y-vb[1])/vb[3],3)))
        print(f.split('/')[-1][:44])
        for r,l in sorted(by.items(),key=lambda t:-len(t[1]))[:3]: print('  r',r,len(l),sorted(l,key=lambda p:(p[1],p[0]))[:14])
