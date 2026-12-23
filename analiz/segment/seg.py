import pickle, numpy as np, math, collections, itertools, sys
R=pickle.load(open('races.pkl','rb'))
R=[r for r in R if r['tip']!='diger']
Xall=np.vstack([r['X'] for r in R]); MU=Xall.mean(0); SD=Xall.std(0)+1e-9
for r in R: r['Z']=(r['X']-MU)/SD
K=R[0]['Z'].shape[1]
SCH={'genel':lambda r:'*','ırk':lambda r:r['breed'],'tür':lambda r:r['tip'],'pist':lambda r:r['surf'],'şehir':lambda r:r['c'],
     'şehir×pist':lambda r:r['c']+'|'+r['surf'],'ırk×tür':lambda r:r['breed']+'|'+r['tip'],
     'şehir×pist×tür':lambda r:r['c']+'|'+r['surf']+'|'+r['tip']}
def fit(D,segf,lam,it=30):
    segs=sorted({segf(r) for r in D}); ix={s:i for i,s in enumerate(segs)}; S=len(segs)
    w=np.zeros(K*(1+S))
    for _ in range(it):
        g=np.zeros_like(w); H=np.zeros((len(w),len(w)))
        for r in D:
            j=ix[segf(r)]; Z=r['Z']; W=w[:K]+w[K*(1+j):K*(2+j)]; s=Z@W; p=np.exp(s-s.max()); p/=p.sum()
            m=p@Z; gr=Z[r['y']]-m; C=(Z.T*p)@Z-np.outer(m,m)
            sl=slice(K*(1+j),K*(2+j))
            g[:K]+=gr; g[sl]+=gr; H[:K,:K]-=C; H[sl,sl]-=C; H[:K,sl]-=C; H[sl,:K]-=C
        pen=np.full(len(w),lam); pen[:K]=0.1
        g-=pen*w; H-=np.diag(pen)
        st=np.linalg.solve(H,g); w-=st
        if abs(st).max()<1e-6: break
    return w,ix
def pred(r,w,ix,segf):
    j=ix.get(segf(r)); W=w[:K]+(w[K*(1+j):K*(2+j)] if j is not None else 0); s=r['Z']@W; p=np.exp(s-s.max()); return p/p.sum()
days=sorted({r['d'] for r in R}); folds=np.array_split(days,5)
OOF=collections.defaultdict(dict); best_lam={}
for nm,segf in SCH.items():
    res={}
    for lam in ([1.0] if nm=='genel' else [2.0,8.0,32.0]):
        ll=0; P={}
        for f in folds:
            fs=set(f); tr=[r for r in R if r['d'] not in fs]; w,ix=fit(tr,segf,lam)
            for i,r in enumerate(R):
                if r['d'] in fs: p=pred(r,w,ix,segf); P[i]=p; ll+=math.log(p[r['y']])
        res[lam]=(ll/len(R),P)
    lam=max(res,key=lambda l:res[l][0]); best_lam[nm]=lam; OOF[nm]=res[lam][1]
    t3=np.mean([r['y'] in np.argsort(-OOF[nm][i])[:3] for i,r in enumerate(R)])
    print(f"{nm:16s} λ={lam:<5} LL/koşu {res[lam][0]:.4f}  ilk3 %{100*t3:.1f}",flush=True)
pickle.dump((OOF,best_lam),open('oof.pkl','wb'))
