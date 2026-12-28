exec(open('/home/claude/kolon/ek.py').read().split("V=[")[0])
def dar(i,legset,maxk=3,back='30',kq=False):
    if len(legset)>maxk: return set(legset)
    L=by[i]; o=list(np.argsort(-P[i])); rk={h:o.index(h)+1 for h in range(len(L))}
    key='kol_formbuyuk_'+back if kq and L[0]['c'] in BUYUK else 'kol_'+back
    add=[h for h in range(len(L)) if h not in legset and rk[h]<=4 and L[h][key]>0]
    return set(legset)|set(add)
def run(budget=144,rule=None,since=None,**kw):
    S=collections.defaultdict(lambda: dict(n=0,cost=0,pay=0,h5=0,h6=0,W=[]))
    for (d,c,last),py in PAY.items():
        if since and d<since: continue
        ks=[(d,c,k) for k in range(last-5,last+1)]
        if not all(k in IX for k in ks): continue
        ii=[IX[k] for k in ks]
        if not all(i in by for i in ii): continue
        cp,kb,cv=opt2([P[i] for i in ii],budget=budget)
        if rule: cp=[dar(i,cp[j],**kw) for j,i in enumerate(ii)]
        kb=math.prod(len(s) for s in cp); h=sum(R[i]['y'] in cp[j] for j,i in enumerate(ii))
        for key in (c,'TÜMÜ'):
            s=S[key]; s['n']+=1; s['cost']+=kb*1.25; s['h5']+=h>=5
            if h==6: s['pay']+=py; s['h6']+=1; s['W'].append(round(py))
    return S
V=[('Şu anki kupon (180 TL)',{}),('+ dar kural (≤3 atlı ayak, ilk 4, kolon 30 gün)',dict(rule=1)),
   ('+ dar kural, yalnız ≤2 atlı ayak',dict(rule=1,maxk=2)),('+ dar kural, kolon 120 gün',dict(rule=1,back='120')),
   ('+ dar kural, kaliteli kolon 30 gün',dict(rule=1,kq=True)),('360 TL (karşılaştırma)',dict(budget=288))]
for since,lab in ((None,'TÜM DÖNEM (Ağu–21 Ara, 535 altılı)'),(half,'2. YARI (09.10–21.12)')):
    print('\n=========',lab,'=========')
    res=[(nm,run(since=since,**kw)) for nm,kw in V]
    for c in sorted(res[0][1],key=lambda c:(c!='TÜMÜ',-res[0][1][c]['n'])):
        print(f"-- {c.upper()} ({res[0][1][c]['n']} altılı)")
        for nm,S in res:
            s=S[c]; print(f"   {nm:46s} ort. {s['cost']/s['n']:5.0f} TL  5+/6 {s['h5']:3d}  6/6 {s['h6']:2d}  ikramiye {s['pay']:>9,.0f}  net {s['pay']-s['cost']:>+9,.0f}  {sorted(s['W'])}")
