exec(open('/home/claude/kolon/ek.py').read().split("V=[")[0])
D=pickle.load(open('/home/claude/stil/ds8.pkl','rb'))
SIG=lambda x: x['tek_kacak'] and x['tip']!='handikap_alt'
ADD=collections.defaultdict(set);MUL=collections.defaultdict(dict)
for x in D:
    if x['d']<dt.date(2026,10,20) or not SIG(x): continue
    j=int(np.argmin(abs(P[x['race']]-x['p']))); ADD[x['race']].add(j); MUL[x['race']][j]=1.34
def adj(i):
    p=P[i].copy()
    for j,m in MUL.get(i,{}).items(): p[j]*=m
    return p/p.sum()
def run(mode,cs=None):
    S=collections.defaultdict(lambda: dict(n=0,cost=0,pay=0,h6=0,W=[]))
    for (d,c,last),py in PAY.items():
        if d<dt.date(2026,10,20): continue
        ks=[(d,c,k) for k in range(last-5,last+1)]
        if not all(k in IX for k in ks): continue
        ii=[IX[k] for k in ks]
        cp,kb,cv=opt2([adj(i) if mode=='carpan' else P[i] for i in ii])
        if mode=='ekle': cp=[set(cp[j])|ADD.get(i,set()) for j,i in enumerate(ii)]
        kb=math.prod(len(s) for s in cp); h=sum(R[i]['y'] in cp[j] for j,i in enumerate(ii))
        for key in (c,'TÜMÜ'):
            s=S[key]; s['n']+=1; s['cost']+=kb*1.25
            if h==6: s['pay']+=py; s['h6']+=1; s['W'].append(round(py))
    return S
a=run(None)
for mode,nm in (('carpan','puan ×1,34'),('ekle','tek kaçağı kupona ekle')):
    b=run(mode); print('=====',nm,'(20 Eki–21 Ara)')
    for c in sorted(a,key=lambda c:(c!='TÜMÜ',-a[c]['n'])):
        x,y=a[c],b[c]; print(f"  {c:11s} {x['n']:3d} | şu an 6/6 {x['h6']:2d} net {x['pay']-x['cost']:>+9,.0f} | yeni ort {y['cost']/y['n']:4.0f} TL 6/6 {y['h6']:2d} net {y['pay']-y['cost']:>+9,.0f} | ek tutan {sorted(set(y['W'])-set(x['W']))} kaybedilen {sorted(set(x['W'])-set(y['W']))}")
