exec(open('/home/claude/kolon/ek.py').read().split("V=[")[0])
D=pickle.load(open('/home/claude/derece/ds6.pkl','rb'))
MUL=collections.defaultdict(dict)
for x in D:
    if x['bt_rk']==1:
        j=int(np.argmin(abs(P[x['race']]-x['p']))); MUL[x['race']][j]=math.exp(0.253)
def adj(i):
    p=P[i].copy()
    for j,m in MUL.get(i,{}).items(): p[j]*=m
    return p/p.sum()
def run(mod,since=None):
    S=collections.defaultdict(lambda: dict(n=0,cost=0,pay=0,h6=0,W=[],h5=0))
    for (d,c,last),py in PAY.items():
        if since and d<since: continue
        ks=[(d,c,k) for k in range(last-5,last+1)]
        if not all(k in IX for k in ks): continue
        ii=[IX[k] for k in ks]
        if not all(i in by for i in ii): continue
        cp,kb,cv=opt2([adj(i) if mod else P[i] for i in ii])
        kb=math.prod(len(s) for s in cp); h=sum(R[i]['y'] in cp[j] for j,i in enumerate(ii))
        for key in (c,'TÜMÜ'):
            s=S[key]; s['n']+=1; s['cost']+=kb*1.25; s['h5']+=h==5
            if h==6: s['pay']+=py; s['h6']+=1; s['W'].append(round(py))
    return S
for since,lab in ((None,'Ağu–21 Ara'),(half,'9 Eki–21 Ara (katsayı bu dönemi görmedi)')):
    a,b=run(False,since),run(True,since); print('=====',lab)
    for c in sorted(a,key=lambda c:(c!='TÜMÜ',-a[c]['n'])):
        x,y=a[c],b[c]; print(f"{c:11s} {x['n']:3d} | şu an 6/6 {x['h6']:2d} 5/6 {x['h5']:3d} net {x['pay']-x['cost']:>+9,.0f} | +derece 6/6 {y['h6']:2d} 5/6 {y['h5']:3d} net {y['pay']-y['cost']:>+9,.0f} | kazanılan {sorted(set(y['W'])-set(x['W']))} kaybedilen {sorted(set(x['W'])-set(y['W']))}")
