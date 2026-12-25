import pickle,numpy as np,math,collections,itertools
exec(open('/home/claude/seg/kurgu.py').read().split('def Pc')[0].split("months=sorted")[0])
P=OOF['ırk']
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
rows=pickle.load(open('/home/claude/kolon/rows.pkl','rb'))
K=collections.defaultdict(dict)
by=collections.defaultdict(list)
for x in rows: by[x['race']].append(x)
KOL={i:np.array([x['kol'] for x in L]) for i,L in by.items()}
def mk(b):
    def g(i):
        p=P[i]
        if i not in KOL: return p
        q=p*np.exp(b*KOL[i]); return q/q.sum()
    return g
import datetime as dt
def run2(nm,getp,since=None):
    n=cost=pay=h5=0;W=[];legs=0
    for (d,c,last),py in PAY.items():
        if since and d<since: continue
        ks=[(d,c,k) for k in range(last-5,last+1)]
        if not all(k in IX for k in ks) or c=='izmir': continue
        ii=[IX[k] for k in ks]
        if not all(i in KOL for i in ii): continue
        ps=[getp(i) for i in ii]; cp,kb,cv=opt2(ps)
        h=sum(R[i]['y'] in cp[j] for j,i in enumerate(ii)); n+=1;cost+=kb*1.25;h5+=h>=5;legs+=h
        if h==6: pay+=py;W.append(round(py))
    print(f"{nm:28s} altılı {n} ayak isabeti %{100*legs/6/n:.1f} 5+/6 {h5} 6/6 {len(W)} ikramiye {pay:,.0f} net {pay-cost:+,.0f} {sorted(W)}")
for b in (0,0.073,0.15):
    run2(f'kolon katsayısı {b}',mk(b))
print('— yalnız 2. yarı (katsayının öğrenilmediği dönem) —')
half=sorted({R[i]['d'] for i in KOL})[len({R[i]['d'] for i in KOL})//2]
for b in (0,0.073,0.15): run2(f'kolon katsayısı {b}',mk(b),since=half)
