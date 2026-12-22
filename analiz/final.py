import pickle, math, numpy as np, json, collections
exec(open('fit.py').read().split("days=sorted")[0])
X=np.vstack([d['X'] for d in data]); mu=X.mean(0); sd=X.std(0)+1e-9
def fit(ds,it=2000,lr=0.08,l2=1.0):
    w=np.zeros(len(K))
    for i in range(it):
        G=np.zeros(len(K))
        for d in ds:
            Z=(d['X']-mu)/sd; s=Z@w; p=np.exp(s-s.max()); p/=p.sum(); G+=Z[d['y']]-p@Z
        w+=lr*(G-l2*w)/len(ds)
    return w
w=fit(data)
json.dump(dict(K=K,mu=mu.round(5).tolist(),sd=sd.round(5).tolist(),w=w.round(5).tolist(),kosu=len(data)),open('puan_v1.json','w'),indent=1)
print(dict(zip(K,np.round(w,3))))
# İzmir 19.11 kontrolü: her 6 koşuluk pencerede kazananlar build_su(puan^1.3, tavan %30, 288) kuponunda mı
import sys; sys.path.insert(0,'/home/claude/atyarisi/engine')
import os; os.environ['KUPON_DAY']='2026-11-19'
import kupon_kur as KK
iz=[ (d,r) for d,r in zip(data,[r for r in R]) if d['city']=='izmir' and str(d['date'])=='2026-11-19']
print('İzmir 19.11 koşu',len(iz))
by={r['k']:(d,r) for d,r in iz}
for st in sorted(by):
    legs=[k for k in range(st,st+6) if k in by]
    if len(legs)<6: continue
    for label,fn in [('yeni',lambda d:np.exp(((d['X']-mu)/sd)@w/1.3)*60),('claude',lambda d:d['cl'])]:
        out={'kosular':{}}; ap={}
        for k in legs:
            d,r=by[k]; pu=fn(d)
            out['kosular'][str(k)]={'atlar':[{'no':x['no']} for x in r['rows']]}
            ap[str(k)]={x['no']:{'puan':float(p)} for x,p in zip(r['rows'],pu)}
        res=KK._build_su_211(out,ap,[str(k) for k in legs],{})
        hit=sum(1 for k in legs if [x['no'] for x in by[k][1]['rows'] if x['fin']=='1'][0] in res['legs'][str(k)])
        print(st,label,f'{hit}/6',res['legs'])
