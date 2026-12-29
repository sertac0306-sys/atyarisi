exec(open('/home/claude/kolon/ek.py').read().split("V=[")[0])
D=pickle.load(open('/home/claude/surp/ds5.pkl','rb'))
DG=collections.defaultdict(set)
for x in D:
    if not (4.5<=x['ganyan']<12) or x['c']=='istanbul' or x['tip'] in ('handikap_ust','satis'): continue
    a=(x['rk']==1)+(x['kol_30']>0)+bool(x.get('buyukten_kucuge'))+(x['X_hiz']>=0.183)
    e=(x.get('hp_fark') is not None and x['hp_fark']>=2)+(x.get('ara') is not None and x['ara']>60)+bool(x['ilk_kosu'])
    if a-e>=2:
        j=int(np.argmin(abs(P[x['race']]-x['p']))); DG[x['race']].add(j)
def run(add,since=None):
    S=collections.defaultdict(lambda: dict(n=0,cost=0,pay=0,h6=0,W=[]))
    for (d,c,last),py in PAY.items():
        if since and d<since: continue
        ks=[(d,c,k) for k in range(last-5,last+1)]
        if not all(k in IX for k in ks): continue
        ii=[IX[k] for k in ks]
        if not all(i in by for i in ii): continue
        cp,kb,cv=opt2([P[i] for i in ii])
        if add: cp=[set(cp[j])|DG.get(i,set()) for j,i in enumerate(ii)]
        kb=math.prod(len(s) for s in cp); h=sum(R[i]['y'] in cp[j] for j,i in enumerate(ii))
        for key in (c,'TÜMÜ'):
            s=S[key]; s['n']+=1; s['cost']+=kb*1.25
            if h==6: s['pay']+=py; s['h6']+=1; s['W'].append(round(py))
    return S
for since,lab in ((None,'Ağu–21 Ara'),(half,'9 Eki–21 Ara')):
    a,b=run(False,since),run(True,since); print('=====',lab)
    for c in sorted(a,key=lambda c:(c!='TÜMÜ',-a[c]['n'])):
        x,y=a[c],b[c]; print(f"{c:11s} {x['n']:3d} altılı | şu anki 6/6 {x['h6']:2d} net {x['pay']-x['cost']:>+9,.0f} | +DEĞER ort {y['cost']/y['n']:5.0f} TL 6/6 {y['h6']:2d} net {y['pay']-y['cost']:>+9,.0f} ek tutanlar {sorted(set(y['W'])-set(x['W']))}")
