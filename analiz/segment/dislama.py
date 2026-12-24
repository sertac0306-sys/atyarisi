exec(open('surpriz_kosu.py').read().split("X=np.array")[0])
src=open('kupon.py').read().split("for nm in (")[0]
src=src.replace("def opt(ps,budget=144):","def opt(ps,budget=144,mt=1,mn=1):").replace("if not 1<=sum(w==1 for w in ws)<=3: continue","if not mn<=sum(w==1 for w in ws)<=mt: continue")
exec(src)   # R (aynı filtre), OOF, IX, PAY, opt
MARKET={'ent_piy','top4_piy','q1','ayri'}
import itertools as _it
TUP=np.array([t for t in _it.product(range(1,9),repeat=6) if math.prod(t)<=144 and sum(x==1 for x in t)==1])
def opt(ps,budget=144,mt=1,mn=1):
    cum=np.ones((6,8))
    for j,p in enumerate(ps):
        c=np.cumsum(np.sort(p)[::-1])[:8]; cum[j,:len(c)]=c; cum[j,len(c):]=-1  # olmayan genişlik geçersiz
    v=np.prod(cum[np.arange(6),TUP-1],axis=1); v[(cum[np.arange(6),TUP-1]<0).any(1)]=-1
    t=TUP[int(np.argmax(v))]
    return [set(np.argsort(-p)[:w]) for p,w in zip(ps,t)], math.prod(t)
F=np.array([r[0] for r in rows]); D=np.array([r[3] for r in rows])
days=sorted(set(D)); half=days[len(days)//2]; TR=D<half
def logit(A,y,l2=1.0,it=200):
    A=np.column_stack([np.ones(len(A)),A]); w=np.zeros(A.shape[1])
    for _ in range(it):
        p=1/(1+np.exp(-A@w)); g=A.T@(y-p)-l2*np.r_[0,w[1:]]; Hs=-(A.T*(p*(1-p)))@A-l2*np.diag(np.r_[0,np.ones(len(w)-1)])
        st=np.linalg.solve(Hs,g); w-=st
        if abs(st).max()<1e-8: break
    return w
def risk_model(use_market):
    cols=[j for j,k in enumerate(names) if use_market or k not in MARKET]
    out={}
    for k in (1,2,3,4):
        cum=np.array([np.sort(OOF['ırk'][i])[::-1][:k].sum() for i in range(len(R))])
        extra=np.log(np.clip(1-cum,1e-3,1)/np.clip(cum,1e-3,1))
        A=np.column_stack([F[:,cols],extra]); mu=A[TR].mean(0); sd=A[TR].std(0)+1e-9; Z=(A-mu)/sd
        y=np.array([float(list(np.argsort(-OOF['ırk'][i])).index(R[i]['y'])>=k) for i in range(len(R))])
        w=logit(Z[TR],y[TR]); out[k]=1/(1+np.exp(-(np.column_stack([np.ones(len(Z)),Z])@w)))
    return out
def leg_probs(i,risk,th):
    p=OOF['ırk'][i]; o=list(np.argsort(-p)); excl=0
    for k in (4,3,2,1):
        if risk[k][i]>=th[k]: excl=k; break
    if not excl: return p,0
    keep=o[excl:]; q=np.zeros_like(p); m=p[keep].sum()
    q[keep]=p[keep]/m*risk[excl][i]          # dışlanan k atın şansı modelin tahmini kadar azaltılır
    q[o[:excl]]=0
    return q,excl
def kupon(risk,th,sel_days):
    n=cost=pay=0; H=collections.Counter(); W=[]; ex=collections.Counter(); exok=collections.Counter()
    for (d,c,last),py in PAY.items():
        if not sel_days(d): continue
        ks=[(d,c,k) for k in range(last-5,last+1)]
        if not all(k in IX for k in ks) or c=='izmir': continue
        ps=[];
        for k in ks:
            i=IX[k]; q,e=leg_probs(i,risk,th) if risk else (OOF['ırk'][i],0); ps.append(q)
            if e: ex[e]+=1; exok[e]+=list(np.argsort(-OOF['ırk'][i])).index(R[i]['y'])>=e
        cp,kb=opt(ps,144,1,1); h=sum(R[IX[k]]['y'] in cp[j] for j,k in enumerate(ks)); H[h]+=1; n+=1; cost+=kb*1.25
        if h==6: pay+=py; W.append(round(py))
    return dict(n=n,h6=H[6],h5=H[5],pay=pay,net=pay-cost,W=sorted(W),ex=dict(ex),exok={k:f"{exok[k]}/{ex[k]}" for k in ex})
for um in (False,True):
    risk=risk_model(um)
    grid=[0.55,0.65,0.75,0.85,1.1]
    best=None
    for t1 in grid:
        for t2 in grid:
            for t34 in grid:
                th={1:t1,2:t2,3:t34,4:t34}
                r=kupon(risk,th,lambda d:d<half)
                sc=r['net']
                if best is None or sc>best[0]: best=(sc,th,r)
    print(f"\n=== risk modeli {'AGF bilgisiyle' if um else 'AGFsiz (yalnız bizim veriler)'} — eşikler ilk yarıda seçildi: {best[1]}")
    print('ilk yarı (öğrenme):',{k:v for k,v in best[2].items() if k!='W'})
    print('ikinci yarı ŞİMDİKİ :',kupon(None,None,lambda d:d>=half))
    print('ikinci yarı DIŞLAMALI:',kupon(risk,best[1],lambda d:d>=half))

print("\n=== sabit, temkinli eşiklerle (öğrenmeden), ikinci yarı ===")
for um in (False,True):
    risk=risk_model(um)
    for k in (1,2,3,4):
        r=risk[k]; y=np.array([float(list(np.argsort(-OOF['ırk'][i])).index(R[i]['y'])>=k) for i in range(len(R))])
        te=~TR
        print(f"{'AGF' if um else 'AGFsiz'} ilk {k} gelmez: " + "  ".join(f"risk≥{t}: koşu %{100*np.mean(r[te]>=t):.0f}, doğru %{100*y[te][r[te]>=t].mean() if (r[te]>=t).any() else 0:.0f}" for t in (0.6,0.7,0.8,0.9)))
    for t in (0.7,0.8,0.9):
        th={1:t,2:t,3:t,4:t}; print(f"   eşik {t}:",{k:v for k,v in kupon(risk,th,lambda d:d>=half).items() if k in('h6','h5','net','W')})
