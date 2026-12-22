import pickle, math, numpy as np, json
exec(open('fit.py').read().split("days=sorted")[0])  # data, K, feats
days=sorted({d['date'] for d in data}); folds=np.array_split(days,5)
agg={n:dict(ll=0,fav=0,t3=0,t4=0,n=0) for n in ['Claude puanı','puan-v0','puan-v0.1 (+galop)','Yeni formül']}
def fit(ds,mu,sd,it=1500,lr=0.08,l2=1.0):
    w=np.zeros(len(K))
    for i in range(it):
        G=np.zeros(len(K))
        for d in ds:
            Z=(d['X']-mu)/sd; s=Z@w; p=np.exp(s-s.max()); p/=p.sum(); G+=Z[d['y']]-p@Z
        w+=lr*(G-l2*w)/len(ds)
    return w
def best_a(ds,key):
    return max(np.arange(0.3,4.01,0.05),key=lambda a:sum(a*math.log(d[key][d['y']])-math.log((d[key]**a).sum()) for d in ds))
for f in folds:
    fs=set(f); tr=[d for d in data if d['date'] not in fs]; te=[d for d in data if d['date'] in fs]
    X=np.vstack([d['X'] for d in tr]); mu=X.mean(0); sd=X.std(0)+1e-9; w=fit(tr,mu,sd)
    A={k:best_a(tr,k) for k in ('cl','v0','v01')}
    for name,how in [('Claude puanı','cl'),('puan-v0','v0'),('puan-v0.1 (+galop)','v01'),('Yeni formül','logit')]:
        for d in te:
            if how=='logit': s=((d['X']-mu)/sd)@w; p=np.exp(s-s.max())
            else: p=d[how]**A[how]
            p=p/p.sum(); r=list(np.argsort(-p)).index(d['y']); a=agg[name]
            a['ll']+=math.log(p[d['y']]); a['fav']+=r==0; a['t3']+=r<3; a['t4']+=r<4; a['n']+=1
for n,a in agg.items():
    print(f"{n:22s} koşu {a['n']}  log-olab/koşu {a['ll']/a['n']:.3f}  favori %{100*a['fav']/a['n']:.1f}  ilk3 %{100*a['t3']/a['n']:.1f}  ilk4 %{100*a['t4']/a['n']:.1f}")
json.dump({n:{k:(v/a['n'] if k!='n' else v) for k,v in a.items()} for n,a in agg.items()},open('cv.json','w'),ensure_ascii=False)
