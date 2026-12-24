import pickle, numpy as np, math, collections
R=[r for r in pickle.load(open('races.pkl','rb')) if r['tip']!='diger']
OOF,_=pickle.load(open('oof.pkl','rb'))
K=['hpz','form','maiden','lnp','ara','ara60','last1','last23','win6','top6','g','gmiss','jr','s3','kg','hiz']
F=[]
for i,r in enumerate(R):
    g=r['g']; q=(1/g)/(1/g).sum(); f=int(np.argmin(g)); X=r['X']; p=OOF['ırk'][i]
    rel=X[f]-X.mean(0)   # favorinin alana göre farkı
    F.append(dict(q=q[f],won=r['y']==f,rel=rel,x=X[f],p=p[f],rk=list(np.argsort(-p)).index(f)+1,g=g[f]))
print('piyasa favorisi koşu',len(F),'beklenen %.1f gerçek %.1f'%(100*np.mean([f['q'] for f in F]),100*np.mean([f['won'] for f in F])))
def rep(ad,sel):
    S=[f for f in F if sel(f)]
    if len(S)<40: return
    e=np.mean([f['q'] for f in S]); a=np.mean([f['won'] for f in S]); se=math.sqrt(e*(1-e)/len(S))
    print(f"{ad:52s} {len(S):4d} favori  piyasa %{100*e:4.1f} → gerçek %{100*a:4.1f}  fark {100*(a-e):+5.1f} (z {(a-e)/se:+.1f})")
rep('bizim sıramızda 1.',lambda f:f['rk']==1)
rep('bizim sıramızda 2-3.',lambda f:2<=f['rk']<=3)
rep('bizim sıramızda 4. ve gerisi',lambda f:f['rk']>=4)
ix={k:i for i,k in enumerate(K)}
for k,lab in [('hiz','hız derecesi alanın'),('hpz','handikap puanı alanın'),('form','formu alanın'),('kg','kilosu alanın'),('jr','jokey formu alanın'),('s3','mesafe/pist sicili alanın'),('g','galop puanı alanın')]:
    v=np.array([f['rel'][ix[k]] for f in F]); lo,hi=np.quantile(v,[.25,.75])
    rep(f'{lab} en kötü çeyreğinde',lambda f,k=k,lo=lo:f['rel'][ix[k]]<=lo)
    rep(f'{lab} en iyi çeyreğinde',lambda f,k=k,hi=hi:f['rel'][ix[k]]>=hi)
rep('uzun ara (60+ gün)',lambda f:f['x'][ix['ara60']]==1)
rep('maiden (ilk koşu)',lambda f:f['x'][ix['maiden']]==1)
rep('son koşusunu kazanmış',lambda f:f['x'][ix['last1']]==1)
rep('düşük ganyan (<2,0)',lambda f:f['g']<2)
rep('ganyan 2,0-3,0',lambda f:2<=f['g']<3)
rep('ganyan 3,0+ (zayıf favori)',lambda f:f['g']>=3)
