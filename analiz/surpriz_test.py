import pickle, numpy as np, math
X,N=pickle.load(open('surpriz.pkl','rb'))
def fit(D,cols,it=60):
    k=1+len(cols); w=np.zeros(k); w[0]=1
    for _ in range(it):
        g=np.zeros(k); Hs=np.zeros((k,k))
        for lq,F,y,_ in D:
            Z=np.column_stack([lq]+[F[:,c] for c in cols]); s=Z@w; p=np.exp(s-s.max()); p/=p.sum()
            m=p@Z; g+=Z[y]-m; Hs-=(Z.T*p)@Z-np.outer(m,m)
        Hs-=1e-2*np.eye(k); st=np.linalg.solve(Hs,g-1e-2*w*0); w-=st
        if abs(st).max()<1e-7: break
    return w, np.sqrt(np.diag(np.linalg.inv(-Hs)))
def ll(D,cols,w):
    s=0
    for lq,F,y,_ in D:
        Z=np.column_stack([lq]+[F[:,c] for c in cols]); v=Z@w; s+=v[y]-v.max()-math.log(np.exp(v-v.max()).sum())
    return s
folds=np.array_split(np.arange(len(X)),5)
def cv(cols):
    t=0
    for f in folds:
        fs=set(f); tr=[X[i] for i in range(len(X)) if i not in fs]; te=[X[i] for i in f]
        w,_=fit(tr,cols); t+=ll(te,cols,w)
    return t/len(X)
base=cv([]); print('koşu',len(X),'yalnız piyasa (son ganyan) LL/koşu %.4f'%base)
print(f"{'işaret':20s} {'katsayı':>8s} {'z':>6s} {'LL farkı':>9s} | ganyan≥6 atlarda: işaret var olanlar  beklenen→gerçek kazanma")
for c,nm in enumerate(N):
    w,se=fit(X,[c]); d=cv([c])-base
    # ganyan>=6 ve işaret 'açık' (ikili ise 1, sürekli ise üst çeyrek)
    vals=np.concatenate([F[:,c] for _,F,_,_ in X]); thr=0.5 if set(np.unique(vals))<= {0.0,1.0} else np.quantile(vals,.75)
    e=a=n=0
    for lq,F,y,g in X:
        q=np.exp(lq); m=(g>=6)&(F[:,c]>thr)
        e+=q[m].sum(); a+=m[y]; n+=m.sum()
    print(f"{nm:20s} {w[1]:+8.3f} {w[1]/se[1]:+6.1f} {d:+9.4f} | {n:5d} at  %{100*e/max(n,1):4.1f} → %{100*a/max(n,1):4.1f}  (oran {a/max(e,1e-9):.2f})")
