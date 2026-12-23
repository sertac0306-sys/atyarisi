import pickle, numpy as np, math, itertools, re, os, collections
X,N=pickle.load(open('surpriz.pkl','rb')); iP=N.index('bizim_puan'); iH=N.index('hiz_iyi')
def fit(D,cols,it=60):
    k=len(cols); w=np.zeros(k)
    for _ in range(it):
        g=np.zeros(k); Hs=np.zeros((k,k))
        for _,F,y,_,_ in D:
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
# koşu düzeyi
for nm in PR:
    ll=t3=t1=0; b=collections.Counter(); bn=collections.Counter()
    for x in X:
        p=PR[nm][x[4]]; y=x[2]; o=list(np.argsort(-p)); r=o.index(y); ll+=math.log(p[y]); t1+=r==0; t3+=r<3
        gy=x[3][y]; band='8-12' if 8<=gy<12 else '5-8' if 5<=gy<8 else '12+' if gy>=12 else '<5'
        bn[band]+=1; b[band]+=r<3
    print(f"{nm:10s} LL {ll/len(X):.4f} fav %{100*t1/len(X):.1f} ilk3 %{100*t3/len(X):.1f} | ilk3'te kazanan: "+'  '.join(f"{k} gny %{100*b[k]/bn[k]:.0f}" for k in ['<5','5-8','8-12','12+']))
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
res={nm:[0,0,0,0,[]] for nm in PR}
for (day,c,last),pay in PAY.items():
    import datetime as dt; d=dt.date.fromisoformat(day); ks=[(d,c,k) for k in range(last-5,last+1)]
    if not all(k in Y for k in ks): continue
    for nm in PR:
        cp,kb=opt([PR[nm][k] for k in ks]); h=sum(Y[k][2] in cp[i] for i,k in enumerate(ks)); r=res[nm]
        r[0]+=1; r[1]+=kb*1.25; r[2]+=h==5
        if h==6: r[3]+=pay; r[4].append(round(pay))
for nm,(n,cost,h5,pay,w) in res.items(): print(f"{nm:10s} altılı {n} tuttu {len(w)} {sorted(w)} 5/6 {h5} ikramiye {pay:,.0f} maliyet {cost:,.0f} net {pay-cost:+,.0f}")
