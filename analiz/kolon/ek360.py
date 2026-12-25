exec(open('/home/claude/kolon/ek.py').read().split("V=[")[0])
def ek_tek(ii,cp,mode):
    # tüm altılıda yalnız 1 ek at: kolonlu, kupon dışı atlar arasında puan olasılığı en yüksek olan
    best=None
    for j,i in enumerate(ii):
        L=by[i]
        for h in range(len(L)):
            if h in cp[j] or not kflag(L[h],mode): continue
            if best is None or P[i][h]>best[0]: best=(P[i][h],j,h)
    cp=[set(s) for s in cp]
    if best: cp[best[1]].add(best[2])
    return cp
def run(budget,mode=None,how=None,since=None):
    S=collections.defaultdict(lambda: dict(n=0,cost=0,pay=0,h5=0,h6=0,W=[]))
    for (d,c,last),py in PAY.items():
        if since and d<since: continue
        ks=[(d,c,k) for k in range(last-5,last+1)]
        if not all(k in IX for k in ks): continue
        ii=[IX[k] for k in ks]
        if not all(i in by for i in ii): continue
        cp,kb,cv=opt2([P[i] for i in ii],budget=budget)
        if how=='her': cp=[ekle(i,cp[j],mode,1,1) for j,i in enumerate(ii)]
        if how=='tek': cp=ek_tek(ii,cp,mode)
        kb=math.prod(len(s) for s in cp); h=sum(R[i]['y'] in cp[j] for j,i in enumerate(ii))
        for key in (c,'TÜMÜ'):
            s=S[key]; s['n']+=1; s['cost']+=kb*1.25; s['h5']+=h>=5
            if h==6: s['pay']+=py; s['h6']+=1; s['W'].append(round(py))
    return S
V=[('180 TL (şu anki)',144,None,None),('360 TL',288,None,None),
   ('360 TL + her ayağa 1 kolonlu at',288,'30q','her'),
   ('360 TL + altılıya tek 1 kolonlu at',288,'30q','tek'),
   ('180 TL + altılıya tek 1 kolonlu at',144,'30q','tek')]
for since,lab in ((None,'TÜM DÖNEM (Ağu–21 Ara, 535 altılı)'),(half,'2. YARI (09.10–21.12)')):
    print('\n=========',lab,'=========')
    res=[(nm,run(b,m,hw,since)) for nm,b,m,hw in V]
    for c in sorted(res[0][1],key=lambda c:(c!='TÜMÜ',-res[0][1][c]['n'])):
        print(f"-- {c.upper()} ({res[0][1][c]['n']} altılı)")
        for nm,S in res:
            s=S[c]; print(f"   {nm:36s} ort. {s['cost']/s['n']:5.0f} TL  5+/6 {s['h5']:3d}  6/6 {s['h6']:2d}  ikramiye {s['pay']:>9,.0f}  maliyet {s['cost']:>8,.0f}  net {s['pay']-s['cost']:>+9,.0f}  {sorted(s['W'])}")
