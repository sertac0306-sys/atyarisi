import pickle, math, numpy as np, collections, itertools, sys
exec(open('bt2.py').read().split('\nby=collections')[0])
sys.path.insert(0,'/home/claude/atyarisi'); from app.tjk import csvparse
HZ=pickle.load(open('hz.pkl','rb'))
miss=tot=0
for d,r in zip(data,R):
    d['k']=r['k']; h=[HZ.get((d['date'],d['city'],r['k'],csvparse.norm(x['nm']))) for x in r['rows']]
    tot+=len(h); miss+=sum(v is None for v in h)
    v=np.array([np.nan if x is None else x for x in h]); m=np.nanmean(v) if np.isfinite(v).any() else 0
    v=np.where(np.isfinite(v),v-m,0.0); d['X2']=np.column_stack([d['X'],v])
print('hız bulunamayan at oranı %.0f%%'%(100*miss/tot))
def fitw(ds,key,it=1500,lr=0.08,l2=1.0):
    X=np.vstack([d[key] for d in ds]); mu=X.mean(0); sd=X.std(0)+1e-9; w=np.zeros(X.shape[1])
    for i in range(it):
        G=np.zeros(len(w))
        for d in ds:
            Z=(d[key]-mu)/sd; s=Z@w; p=np.exp(s-s.max()); p/=p.sum(); G+=Z[d['y']]-p@Z
        w+=lr*(G-l2*w)/len(ds)
    return w,mu,sd
days=sorted({d['date'] for d in data}); folds=np.array_split(days,5)
for f in folds:
    fs=set(f); tr=[d for d in data if d['date'] not in fs]
    for key,out in (('X','p1'),('X2','p2')):
        w,mu,sd=fitw(tr,key)
        for d in data:
            if d['date'] in fs: s=((d[key]-mu)/sd)@w; p=np.exp(s-s.max()); d[out]=p/p.sum()
print('hız ağırlığı (son katman, std birimi): %.3f'%w[-1])
SC=collections.defaultdict(lambda:collections.defaultdict(float))
for d in data:
    for out in ('p1','p2'):
        p=d[out]; r=list(np.argsort(-p)).index(d['y']); s=SC[(d['city'],out)]
        s['n']+=1; s['ll']+=math.log(p[d['y']]); s['t3']+=r<3; s['t1']+=r==0
def opt(ps,budget=144,max_tek=3,min_tek=1):
    cum=[np.cumsum(np.sort(p)[::-1])[:8] for p in ps]; best=None
    for ws in itertools.product(*[range(1,len(c)+1) for c in cum]):
        if math.prod(ws)>budget: continue
        nt=sum(w==1 for w in ws)
        if not min_tek<=nt<=max_tek: continue
        cv=math.prod(c[w-1] for c,w in zip(cum,ws))
        if best is None or cv>best[0]: best=(cv,ws)
    return [set(np.argsort(-p)[:w]) for p,w in zip(ps,best[1])], math.prod(best[1])
by=collections.defaultdict(dict)
for d in data: by[(d['city'],str(d['date']))][d['k']]=d
KP=collections.defaultdict(lambda:collections.defaultdict(float)); W=collections.defaultdict(list)
for (day,c,bet),a in A.items():
    if not a['legs'] or a['pay'] is None: continue
    ks=by.get((c,day),{})
    if not all(k in ks for k,_ in a['legs']): continue
    rs=[ks[k] for k,_ in a['legs']]
    for out in ('p1','p2'):
        cp,kb=opt([d[out] for d in rs]); h=sum(d['y'] in cp[i] for i,d in enumerate(rs)); s=KP[(c,out)]
        s['n']+=1; s['cost']+=kb*1.25; s['h5']+=h==5; s['ayak']+=h
        if h==6: s['w']+=1; s['pay']+=a['pay']; W[(c,out)].append(round(a['pay']))
cities=sorted({c for c,_ in SC})
print('\n=== 517 koşu (galoplu puan-v1) ve 91 sheet altılısı, 180 TL 1-3 tek ===')
print(f"{'şehir':10s} {'koşu':>4s} | ilk3: puan → +hız | LL farkı | altılı | tuttu puan→+hız | 5/6 | net puan → +hız")
for c in cities+['TOPLAM']:
    if c=='TOPLAM':
        a1={k:sum(SC[(x,'p1')][k] for x in cities) for k in ('n','ll','t3')}; a2={k:sum(SC[(x,'p2')][k] for x in cities) for k in ('n','ll','t3')}
        k1={k:sum(KP[(x,'p1')][k] for x in cities) for k in ('n','cost','h5','w','pay')}; k2={k:sum(KP[(x,'p2')][k] for x in cities) for k in ('n','cost','h5','w','pay')}
    else: a1,a2,k1,k2=SC[(c,'p1')],SC[(c,'p2')],KP[(c,'p1')],KP[(c,'p2')]
    print(f"{c:10s} {int(a1['n']):4d} | %{100*a1['t3']/a1['n']:.0f} → %{100*a2['t3']/a2['n']:.0f} | {(a2['ll']-a1['ll'])/a1['n']:+.3f} | {int(k1['n']):3d} | {int(k1['w'])} → {int(k2['w'])} | {int(k1['h5'])}→{int(k2['h5'])} | {k1['pay']-k1['cost']:+,.0f} → {k2['pay']-k2['cost']:+,.0f}")
for k,v in W.items(): print(k,v)
