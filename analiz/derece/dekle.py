exec(open('/home/claude/derece/dkupon.py').read().split("for since,lab")[0])
ADD=collections.defaultdict(dict)
for x in D:
    if x['bt_rk']==1 and x['rk']>=4:
        j=int(np.argmin(abs(P[x['race']]-x['p']))); ADD['tum'].setdefault(x['race'],set()).add(j)
        if x['dist']<2000: ADD['kisa'].setdefault(x['race'],set()).add(j)
def run2(mode,since=None):
    S=collections.defaultdict(lambda: dict(n=0,cost=0,pay=0,h6=0,W=[]))
    for (d,c,last),py in PAY.items():
        if since and d<since: continue
        ks=[(d,c,k) for k in range(last-5,last+1)]
        if not all(k in IX for k in ks): continue
        ii=[IX[k] for k in ks]
        if not all(i in by for i in ii): continue
        cp,kb,cv=opt2([P[i] for i in ii])
        if mode: cp=[set(cp[j])|ADD[mode].get(i,set()) for j,i in enumerate(ii)]
        kb=math.prod(len(s) for s in cp); h=sum(R[i]['y'] in cp[j] for j,i in enumerate(ii))
        for key in (c,'TÜMÜ'):
            s=S[key]; s['n']+=1; s['cost']+=kb*1.25
            if h==6: s['pay']+=py; s['h6']+=1; s['W'].append(round(py))
    return S
for since,lab in ((None,'Ağu–21 Ara'),(half,'9 Eki–21 Ara')):
    a=run2(None,since); print('=====',lab)
    for mode,nm in (('tum','derece 1. & puan 4+ ekle'),('kisa','aynısı, 2000 m altı')):
        b=run2(mode,since)
        for c in sorted(a,key=lambda c:(c!='TÜMÜ',-a[c]['n'])):
            x,y=a[c],b[c]; print(f"{nm[:14]:14s} {c:11s} {x['n']:3d} | şu an 6/6 {x['h6']:2d} net {x['pay']-x['cost']:>+9,.0f} | ekli ort {y['cost']/y['n']:5.0f} TL 6/6 {y['h6']:2d} net {y['pay']-y['cost']:>+9,.0f} | ek tutan {sorted(set(y['W'])-set(x['W']))}")
