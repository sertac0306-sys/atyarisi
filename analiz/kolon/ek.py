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
V=[('Şu anki kupon (180 TL)',None,0,1),
   ('+ her ayağa 1 kolonlu at',"30",1,1),
   ('+ her ayağa 1 kolonlu at (kaliteli)',"30q",1,1),
   ('+ her ayağa 1 kolonlu at, puanda 5+ sıradan',"30q",1,5),
   ('+ ayaktaki tüm kolonlu atlar (kaliteli)',"30q",9,1),
   ('+ her ayağa 1 kolonlu at, 120 gün kaliteli',"120q",1,1)]
for since,lab in ((None,'TÜM DÖNEM (Ağu–21 Ara, 535 altılı)'),(half,'2. YARI (09.10–21.12)')):
    print('\n=========',lab,'=========')
    res=[(nm,run(m,cp,mr,since)) for nm,m,cp,mr in V]
    for c in sorted(res[0][1],key=lambda c:(c!='TÜMÜ',-res[0][1][c]['n'])):
        print(f"-- {c.upper()} ({res[0][1][c]['n']} altılı)")
        for nm,S in res:
            s=S[c]; print(f"   {nm:44s} ort. {s['cost']/s['n']:6.0f} TL  5+/6 {s['h5']:3d}  6/6 {s['h6']:2d}  ikramiye {s['pay']:>9,.0f}  maliyet {s['cost']:>8,.0f}  net {s['pay']-s['cost']:>+9,.0f}  {sorted(s['W'])}")
