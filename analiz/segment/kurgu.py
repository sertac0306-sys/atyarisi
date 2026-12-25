import pickle, numpy as np, math, itertools, re, os, datetime as dt, collections
exec(open('kupon.py').read().split("for nm in")[0])
def fam(t):
    u=t.upper()
    for k,v in [('MAIDEN','Maiden'),('SATIŞ','Satış'),('HANDIKAP','Handikap'),('ŞARTLI','Şartlı'),('KV','KV')]:
        if k in u: return v
    return 'Grup'
P=OOF['ırk']
# segment sıcaklığı: p^t, ayları dışarıda bırakarak (leave-one-month-out)
def seg(r): return (fam(r['typ']), r['c'] if r['c'] in ('istanbul','ankara','izmir','bursa','adana') else 'diger', r['surf'])
def fit_t(idx):
    best=(None,-1e18)
    for t in np.arange(0.5,1.81,0.05):
        ll=0
        for i in idx:
            q=P[i]**t; q/=q.sum(); ll+=math.log(q[R[i]['y']]+1e-12)
        if ll>best[1]: best=(t,ll)
    return best[0]
months=sorted({r['d'].month for r in R}); T={}
for m in months:
    tr=[i for i,r in enumerate(R) if r['d'].month!=m]
    by=collections.defaultdict(list)
    for i in tr: by[seg(R[i])].append(i)
    for i,r in enumerate(R):
        if r['d'].month!=m: continue
        g=by.get(seg(r),[])
        T[i]=T.get(('t',m,seg(r))) or None
    for s,g in by.items():
        t=fit_t(g) if len(g)>=60 else 1.0
        T[('t',m,s)]=t
def Pc(i):
    t=T.get(('t',R[i]['d'].month,seg(R[i])),1.0); q=P[i]**t; return q/q.sum()
def opt2(ps,budget=144,ban=None):
    ords=[]; cums=[]
    for j,p in enumerate(ps):
        o=list(np.argsort(-p))
        if ban and j in ban: o=o[1:]
        ords.append(o); cums.append(np.cumsum(p[o])[:8])
    best=None
    for ws in itertools.product(*[range(1,len(c)+1) for c in cums]):
        if math.prod(ws)>budget or sum(w==1 for w in ws)!=1: continue
        cv=math.prod(c[w-1] for c,w in zip(cums,ws))
        if best is None or cv>best[0]: best=(cv,ws)
    return [set(o[:w]) for o,w in zip(ords,best[1])], math.prod(best[1]), best[0]
def run(nm,getp,banfn=None):
    n=cost=pay=h5=0; W=[]; legs=0; ev=0
    for (d,c,last),py in PAY.items():
        ks=[(d,c,k) for k in range(last-5,last+1)]
        if not all(k in IX for k in ks) or c=='izmir': continue
        ii=[IX[k] for k in ks]; ps=[getp(i) for i in ii]
        ban=banfn(ps) if banfn else None
        cp,kb,cv=opt2(ps,ban=ban); h=sum(R[i]['y'] in cp[j] for j,i in enumerate(ii))
        n+=1; cost+=kb*1.25; h5+=h>=5; legs+=h; ev+=cv
        if h==6: pay+=py; W.append(round(py))
    print(f"{nm:34s} altılı {n} ayak isabeti %{100*legs/6/n:.1f} 5+/6 {h5} 6/6 {len(W)} ikramiye {pay:,.0f} net {pay-cost:+,.0f} {sorted(W)}")
run('Segment ayarlı olasılık',Pc)
# Sertaç'ın önerisi: puan birincisine yalnız 2 ayakta şans ver (birincinin en güçlü olduğu 2 ayak), diğer 4 ayakta birinci yazılmaz
def ban2(ps):
    s=sorted(range(6),key=lambda j:-ps[j].max()); return set(s[2:])
run('Birinciye yalnız 2 ayakta şans',lambda i:P[i],ban2)
run('Birinciye yalnız 3 ayakta şans',lambda i:P[i],lambda ps:set(sorted(range(6),key=lambda j:-ps[j].max())[3:]))
run('Segment ayarlı + 2 ayak kuralı',Pc,ban2)
