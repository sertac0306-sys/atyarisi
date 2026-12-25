import pickle,numpy as np,math,collections,itertools,datetime as dt
src=open('/home/claude/seg/kurgu.py').read()
exec(src.split('def Pc')[0].split("months=sorted")[0])
P=OOF['ırk']
exec(src[src.index('def opt2'):src.index('def run(')])
BUYUK={'istanbul','ankara','izmir','bursa','adana','kocaeli'}
rows=pickle.load(open('/home/claude/kolon/rows2.pkl','rb'))
by=collections.defaultdict(list)
for x in rows: by[x['race']].append(x)
def kflag(x,mode):
    if mode=='30': return x['kol_30']>0
    if mode=='30q': return (x['kol_formbuyuk_30']>0) if x['c'] in BUYUK else x['kol_30']>0
    if mode=='120q': return (x['kol_formbuyuk_120']>0) if x['c'] in BUYUK else x['kol_120']>0
def ekle(i,legset,mode,cap,minrk):
    L=by[i]; o=list(np.argsort(-P[i])); rk={h:o.index(h)+1 for h in range(len(L))}
    c=[h for h in range(len(L)) if h not in legset and kflag(L[h],mode) and rk[h]>=minrk]
    c.sort(key=lambda h:-P[i][h])
    return set(legset)|set(c[:cap])
half=dt.date(2026,10,9)
def run(mode=None,cap=0,minrk=1,since=None):
    S=collections.defaultdict(lambda: dict(n=0,cost=0,pay=0,h5=0,h6=0,W=[]))
    for (d,c,last),py in PAY.items():
        if since and d<since: continue
        ks=[(d,c,k) for k in range(last-5,last+1)]
        if not all(k in IX for k in ks): continue
        ii=[IX[k] for k in ks]
        if not all(i in by for i in ii): continue
        cp,kb,cv=opt2([P[i] for i in ii])
        if mode: cp=[ekle(i,cp[j],mode,cap,minrk) for j,i in enumerate(ii)]
        kb=math.prod(len(s) for s in cp); h=sum(R[i]['y'] in cp[j] for j,i in enumerate(ii))
        for key in (c,'TÜMÜ'):
            s=S[key]; s['n']+=1; s['cost']+=kb*1.25; s['h5']+=h>=5
            if h==6: s['pay']+=py; s['h6']+=1; s['W'].append(round(py))
    return S

import os,sys
sys.path.insert(0,'/home/claude/atyarisi')
from app.tjk import csvparse
NM={}
for fn in sorted(os.listdir('/home/claude/fit/csv')):
    day,c=fn[:-4].split('_'); d=dt.date.fromisoformat(day)
    if d<dt.date(2026,7,1): continue
    try: cd=csvparse.parse(open('/home/claude/fit/csv/'+fn,encoding='utf-8',errors='replace').read(),'results')
    except Exception: continue
    for rc in cd.races:
        rs=[a for a in rc.runners if a.pos and a.ganyan]
        if len(rs)<4 or sum(a.pos==1 for a in rs)!=1: continue
        NM[(d,c,rc.no)]=[(a.no,csvparse.split_name(a.name)[0].strip().title(),a.ganyan) for a in rs]
out=[]
for (d,c,last),py in sorted(PAY.items()):
    ks=[(d,c,k) for k in range(last-5,last+1)]
    if not all(k in IX for k in ks): continue
    ii=[IX[k] for k in ks]
    if not all(i in by for i in ii): continue
    cp0,kb0,cv=opt2([P[i] for i in ii])
    cp1=[ekle(i,cp0[j],"30q",1,1) for j,i in enumerate(ii)]
    h0=sum(R[i]['y'] in cp0[j] for j,i in enumerate(ii)); h1=sum(R[i]['y'] in cp1[j] for j,i in enumerate(ii))
    if h1<6 and h0<6: continue
    kb1=math.prod(len(s) for s in cp1)
    legs=[]
    for j,(i,k) in enumerate(zip(ii,ks)):
        nm=NM[k]; o=list(np.argsort(-P[i])); w=R[i]['y']
        def lab(h): return str(nm[h][0])
        base=[lab(h) for h in sorted(cp0[j],key=lambda h:o.index(h))]
        ek=[lab(h) for h in cp1[j]-cp0[j]]
        tag='kolonla kurtuldu' if (w in cp1[j] and w not in cp0[j]) else ''
        legs.append((k[2],base,ek,f"{nm[w][0]} {nm[w][1]} (gny {nm[w][2]}, puan sırası {o.index(w)+1})",tag))
    out.append((d,c,last,py,h0,kb0,h1,kb1,legs))
for d,c,last,py,h0,kb0,h1,kb1,legs in out:
    durum='İKİSİ DE TUTTU' if h0==6 else 'YALNIZ KOLONLU TUTTU'
    print(f"\n### {d:%d.%m.%Y} {c.title()} – altılı (koşu {last-5}-{last}) – ikramiye {py:,.0f} TL – {durum}")
    print(f"    Şu anki kupon: {kb0} komb / {kb0*1.25:,.0f} TL ({h0}/6)   Kolonlu: {kb1} komb / {kb1*1.25:,.0f} TL")
    for k,base,ek,win,tag in legs:
        print(f"    {k}. koşu: {'-'.join(base)}{'  + '+','.join(ek) if ek else ''}  → kazanan {win} {'⇐ '+tag if tag else ''}")
