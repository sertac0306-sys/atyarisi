import pickle, numpy as np, math, itertools, re, os, collections
X,N=pickle.load(open('surpriz.pkl','rb')); iP=N.index('bizim_puan'); iH=N.index('hiz_iyi')
def fit(D,cols,it=60):
    k=len(cols); w=np.zeros(k)
    for _ in range(it):
        g=np.zeros(k); Hs=np.zeros((k,k))
        for xx in D:
            F,y=xx[1],xx[2]
            Z=F[:,cols]; s=Z@w; p=np.exp(s-s.max()); p/=p.sum(); m=p@Z; g+=Z[y]-m; Hs-=(Z.T*p)@Z-np.outer(m,m)
        st=np.linalg.solve(Hs-1e-3*np.eye(k),g); w-=st
        if abs(st).max()<1e-8: break
    return w
days=sorted({x[4][0] for x in X}); folds=np.array_split(days,5)
PR={'puan':{},'puan+hız':{}}
for f in folds:
    fs=set(f); tr=[x for x in X if x[4][0] not in fs]
    for nm,cols in (('puan',[iP]),('puan+hız',[iP,iH])):
        w=fit(tr,cols)
        for x in X:
            if x[4][0] in fs:
                s=x[1][:,cols]@w; p=np.exp(s-s.max()); PR[nm][x[4]]=p/p.sum()
    print('ağırlıklar (son katman)',w)

SC=collections.defaultdict(lambda:collections.defaultdict(float))
for x in X:
    for nm in PR:
        p=PR[nm][x[4]]; y=x[2]; r=list(np.argsort(-p)).index(y); s_=SC[(x[4][1],nm)]
        s_['n']+=1; s_['ll']+=math.log(p[y]); s_['t3']+=r<3
# altılı: son altılı, 180 TL
PAY={}
for fn in os.listdir('csv'):
    day,c=fn[:-4].split('_'); t=open('csv/'+fn,encoding='utf-8',errors='replace').read()
    for m in re.finditer(r"6'LI GANYAN\([^)]*\)\s*:([\d.]+,\d\d) TL",t):
        hs=re.findall(r"^(\d+)\. Kosu",t[:m.start()],re.M)
        if hs: PAY[(day,c,int(hs[-1]))]=float(m[1].replace('.','').replace(',','.'))
def opt(ps,budget=144,max_tek=3,min_tek=1):
    cum=[np.cumsum(np.sort(p)[::-1])[:8] for p in ps]; best=None
    for ws in itertools.product(*[range(1,len(c)+1) for c in cum]):
        if math.prod(ws)>budget: continue
        nt=sum(w==1 for w in ws)
        if not min_tek<=nt<=max_tek: continue
        cv=math.prod(c[w-1] for c,w in zip(cum,ws))
        if best is None or cv>best[0]: best=(cv,ws)
    return [set(np.argsort(-p)[:w]) for p,w in zip(ps,best[1])], math.prod(best[1])
Y={x[4]:x for x in X}
res=collections.defaultdict(lambda:[0,0,0,0,[]])
for (day,c,last),pay in PAY.items():
    import datetime as dt; d=dt.date.fromisoformat(day); ks=[(d,c,k) for k in range(last-5,last+1)]
    if not all(k in Y for k in ks): continue
    for nm in PR:
        cp,kb=opt([PR[nm][k] for k in ks]); h=sum(Y[k][2] in cp[i] for i,k in enumerate(ks)); r=res[(c,nm)]
        r[0]+=1; r[1]+=kb*1.25; r[2]+=h==5
        if h==6: r[3]+=pay; r[4].append(round(pay))

cities=sorted({c for c,_ in SC})
print(f"{'şehir':10s} koşu | ilk3 puan→+hız | LL farkı | altılı | tuttu | 5/6 | net puan → +hız")
for c in cities+['TOPLAM']:
    L=cities if c=='TOPLAM' else [c]
    a1={k:sum(SC[(x,'puan')][k] for x in L) for k in ('n','ll','t3')}; a2={k:sum(SC[(x,'puan+hız')][k] for x in L) for k in ('n','ll','t3')}
    r1=[sum(res[(x,'puan')][i] for x in L) for i in range(4)]; r2=[sum(res[(x,'puan+hız')][i] for x in L) for i in range(4)]
    w1=sum((res[(x,'puan')][4] for x in L),[]); w2=sum((res[(x,'puan+hız')][4] for x in L),[])
    print(f"{c:10s} {int(a1['n']):4d} | %{100*a1['t3']/a1['n']:.0f} → %{100*a2['t3']/a2['n']:.0f} | {(a2['ll']-a1['ll'])/a1['n']:+.3f} | {r1[0]:3d} | {len(w1)} → {len(w2)} | {r1[2]}→{r2[2]} | {r1[3]-r1[1]:+,.0f} → {r2[3]-r2[1]:+,.0f}   {sorted(w1)} → {sorted(w2)}")
