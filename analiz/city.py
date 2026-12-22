import json,re,collections,unicodedata, numpy as np, math
exec(open('cv.py').read().split("for f in folds:")[0])
for d,r in zip(data,R): d['k']=r['k']; d['nos']=[x['no'] for x in r['rows']]
print(collections.Counter(d['city'] for d in data))
def fitc(ds,mu,sd,w0,lam,it=800,lr=0.08):
    w=w0.copy()
    for i in range(it):
        G=np.zeros(len(K))
        for d in ds:
            Z=(d['X']-mu)/sd; s=Z@w; p=np.exp(s-s.max()); p/=p.sum(); G+=Z[d['y']]-p@Z
        w+=lr*(G-lam*(w-w0))/max(len(ds),1)
    return w
LAMS=[100,300]
P={'cl':{},'gen':{}}; P.update({('c',l):{} for l in LAMS})
for f in folds:
    fs=set(f); tr=[d for d in data if d['date'] not in fs]; te=[d for d in data if d['date'] in fs]
    X=np.vstack([d['X'] for d in tr]); mu=X.mean(0); sd=X.std(0)+1e-9; wg=fit(tr,mu,sd); a=best_a(tr,'cl')
    def pr(d,w): s=((d['X']-mu)/sd)@w; p=np.exp(s-s.max()); return p/p.sum()
    for d in te: P['gen'][id(d)]=pr(d,wg); p=d['cl']**a; P['cl'][id(d)]=p/p.sum()
    for c in {d['city'] for d in te}:
        trc=[d for d in tr if d['city']==c]
        for l in LAMS:
            wc=fitc(trc,mu,sd,wg,l)
            for d in te:
                if d['city']==c: P[('c',l)][id(d)]=pr(d,wc)
import pickle; pickle.dump({k:{i:v for i,v in P[k].items()} for k in P},open('cityP2.pkl','wb'))
# koşu düzeyi şehir şehir
cities=sorted({d['city'] for d in data})
print(f"{'şehir':10s} n   " + "  ".join(f"{str(k):>14s}" for k in P))
for c in cities+['HEPSİ']:
    ds=[d for d in data if c=='HEPSİ' or d['city']==c]
    row=[]
    for k in P:
        ll=np.mean([math.log(P[k][id(d)][d['y']]) for d in ds]); fav=np.mean([np.argmax(P[k][id(d)])==d['y'] for d in ds])
        row.append(f"{ll:6.3f} %{100*fav:4.1f}")
    print(f"{c:10s} {len(ds):3d} "+"  ".join(f"{x:>14s}" for x in row))
