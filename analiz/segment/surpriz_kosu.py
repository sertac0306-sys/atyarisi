import pickle, numpy as np, math, collections
R=[r for r in pickle.load(open('races.pkl','rb')) if r['tip']!='diger']
OOF,_=pickle.load(open('oof.pkl','rb'))
K=['hpz','form','maiden','lnp','ara','ara60','last1','last23','win6','top6','g','gmiss','jr','s3','kg','hiz']; ix={k:i for i,k in enumerate(K)}
def H(p): p=p[p>0]; return -(p*np.log(p)).sum()
rows=[];names=None
for i,r in enumerate(R):
    p=OOF['ırk'][i]; g=r['g']; q=(1/g)/(1/g).sum(); X=r['X']; n=len(p)
    ps=np.sort(p)[::-1]; qs=np.sort(q)[::-1]
    f=dict(n=n, ent_biz=H(p)/math.log(n), top4_biz=ps[:4].sum(), p1=ps[0], gap=ps[0]-ps[1],
           ent_piy=H(q)/math.log(n), top4_piy=qs[:4].sum(), q1=qs[0],
           ayri=float(set(np.argsort(-p)[:4])!=set(np.argsort(-q)[:4])),
           hp_sd=X[:,ix['hpz']].std(), maiden=X[:,ix['maiden']].mean(), ara60=X[:,ix['ara60']].mean(),
           hiz_sd=X[:,ix['hiz']].std(), galopsuz=X[:,ix['gmiss']].mean(), form_ort=X[:,ix['form']].mean(),
           handikap=float(r['tip'].startswith('handikap')), maiden_k=float(r['tip']=='maiden'), sartli=float(r['tip']=='sartli'),
           kv=float(r['tip']=='kv_grup'), arap=float(r['breed']=='A'), cim=float(r['surf']=='Çim'), sentetik=float(r['surf']=='Sentetik'),
           uzun=float(r['dist']>=1900), kisa=float(r['dist']<=1200))
    names=list(f); y_piy=float(list(np.argsort(-q)).index(r['y'])>=4); y_biz=float(list(np.argsort(-p)).index(r['y'])>=4)
    rows.append(([f[k] for k in names],y_piy,y_biz,r['d']))
X=np.array([r[0] for r in rows]); MU=X.mean(0); SD=X.std(0)+1e-9; Z=(X-MU)/SD
D=np.array([r[3] for r in rows]); days=sorted(set(D)); folds=np.array_split(days,5)
def logit(Ztr,ytr,l2=1.0,it=300):
    w=np.zeros(Ztr.shape[1]+1); A=np.column_stack([np.ones(len(Ztr)),Ztr])
    for _ in range(it):
        p=1/(1+np.exp(-A@w)); g=A.T@(ytr-p)-l2*np.r_[0,w[1:]]; Hs=-(A.T*(p*(1-p)))@A-l2*np.diag(np.r_[0,np.ones(len(w)-1)])
        st=np.linalg.solve(Hs,g); w-=st
        if abs(st).max()<1e-8: break
    return w
def auc(s,y):
    o=np.argsort(s); r=np.empty(len(s)); r[o]=np.arange(1,len(s)+1); n1=y.sum(); n0=len(y)-n1
    return (r[y==1].sum()-n1*(n1+1)/2)/(n1*n0)
for nm,j in (('piyasanın ilk 4 atı dışından kazanan',1),('bizim ilk 4 atımız dışından kazanan',2)):
    y=np.array([r[j] for r in rows]); pr=np.zeros(len(y))
    for f in folds:
        te=np.isin(D,f); w=logit(Z[~te],y[~te]); pr[te]=1/(1+np.exp(-(np.column_stack([np.ones(te.sum()),Z[te]])@w)))
    print(f"\n{nm}: genel oran %{100*y.mean():.1f}, önceden tahmin gücü (AUC) {auc(pr,y):.3f}  (0,5 = hiç, 1 = tam)")
    q=np.quantile(pr,[0.2,0.4,0.6,0.8])
    for lo,hi,lab in [(0,q[0],'en düşük %20'),(q[0],q[1],'2. dilim'),(q[1],q[2],'3. dilim'),(q[2],q[3],'4. dilim'),(q[3],1,'en yüksek %20')]:
        m=(pr>=lo)&(pr<=hi); print(f"   tahmini sürpriz riski {lab:14s}: koşu {m.sum():4d}  gerçek sürpriz %{100*y[m].mean():.0f}")
    w=logit(Z,y); top=sorted(zip(names,w[1:]),key=lambda x:-abs(x[1]))[:8]
    print('   en etkili işaretler:',', '.join(f"{k} {v:+.2f}" for k,v in top))
