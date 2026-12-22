import pickle, math, numpy as np, collections
exec(open('cv.py').read().split("for f in folds:")[0])
# R ile data hizalı (fit.py aynı listeden kurar)
for d,r in zip(data,R): d['k']=r['k']; d['nos']=[x['no'] for x in r['rows']]
P={'cl':{},'new':{}}
for f in folds:
    fs=set(f); tr=[d for d in data if d['date'] not in fs]; te=[d for d in data if d['date'] in fs]
    X=np.vstack([d['X'] for d in tr]); mu=X.mean(0); sd=X.std(0)+1e-9; w=fit(tr,mu,sd); a=best_a(tr,'cl')
    for d in te:
        s=((d['X']-mu)/sd)@w; p=np.exp(s-s.max()); P['new'][id(d)]=p/p.sum()
        p=d['cl']**a; P['cl'][id(d)]=p/p.sum()
def coupon(ps):  # 1 tek + 4-4-3-3-2: tek = en yüksek favori olasılığı; sonra kalan ayaklara ilk olasılık sırasına göre 4,4,3,3,2
    top=[p.max() for p in ps]; t=int(np.argmax(top))
    rest=sorted([i for i in range(6) if i!=t],key=lambda i:-np.sort(ps[i])[-4:].sum())
    n={t:1}
    for i,m in zip(rest,[4,4,3,3,2]): n[i]=m
    return {i:set(np.argsort(-ps[i])[:n[i]]) for i in range(6)}
by=collections.defaultdict(dict)
for d in data: by[(d['city'],d['date'])][d['k']]=d
res={'cl':collections.Counter(),'new':collections.Counter()}; legs={'cl':0,'new':0}; W=0; lst=[]
for (c,day),ks in sorted(by.items(),key=lambda x:x[0][1]):
    s=sorted(ks); wins=set()
    for st in s:
        if all(k in ks for k in range(st,st+6)): wins.add(st); break
    for st in reversed(s):
        if all(k in ks for k in range(st-5,st+1)): wins.add(st-5); break
    for st in wins:
        rs=[ks[k] for k in range(st,st+6)]; W+=1
        for m in ('cl','new'):
            cp=coupon([P[m][id(d)] for d in rs]); h=sum(d['y'] in cp[i] for i,d in enumerate(rs)); res[m][h]+=1; legs[m]+=h
            if h==6: lst.append((m,c,str(day),st))
print('altılı',W)
for m in res: print(m,'6/6',res[m][6],'5/6',res[m][5],'4/6',res[m][4],'ort ayak',round(legs[m]/W,2))
for x in lst: print(x)
