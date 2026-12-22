import numpy as np, math, collections
exec(open('cv.py').read().split("for f in folds:")[0])
S={};T={}
for f in folds:
    fs=set(f); tr=[d for d in data if d['date'] not in fs]; te=[d for d in data if d['date'] in fs]
    X=np.vstack([d['X'] for d in tr]); mu=X.mean(0); sd=X.std(0)+1e-9; wg=fit(tr,mu,sd)
    sc=lambda d:((d['X']-mu)/sd)@wg
    for d in te:
        trc=[x for x in tr if x['city']==d['city']]
        def ll(a,ds): return sum(a*sc(x)[x['y']]-np.log(np.exp(a*sc(x)).sum()) for x in ds)
        key=(id(f),d['city'])
        if key not in T: T[key]=max(np.arange(0.5,1.81,0.05),key=lambda a:ll(a,trc)) if len(trc)>=15 else 1.0
        S[id(d)]=(sc(d),T[key])
res=collections.defaultdict(lambda:[0,0,0,0,0])
for d in data:
    s,a=S[id(d)]
    for k,aa in (('gen',1.0),('temp',a)):
        p=np.exp(aa*s-(aa*s).max()); p/=p.sum()
        for c in (d['city'],'HEPSİ'):
            r=res[(c,k)]; r[0]+=math.log(p[d['y']]); r[1]+=1
print({k:round(v[0]/v[1],3) for k,v in sorted(res.items())})
print(sorted({(c,round(a,2)) for (fid,c),a in T.items()}))
