src=open('kupon.py').read().split("for nm in (")[0]
src=src.replace("def opt(ps,budget=144):","def opt(ps,budget=144,mt=1,mn=1):").replace("if not 1<=sum(w==1 for w in ws)<=3: continue","if not mn<=sum(w==1 for w in ws)<=mt: continue")
exec(src)
import collections
A_,B_=-0.61,0.987; T=(math.log(10000)-A_)/B_   # Σ -ln q ≥ T  ⇔ tahmini ödeme ≥ 10 bin
P={i:OOF['ırk'][i] for i in range(len(R))}; Q={i:(1/r['g'])/(1/r['g']).sum() for i,r in enumerate(R)}
def score(sets,ps,qs,step=0.25):
    # DP: Σ_{kombinasyon: Σc≥T} Π p   (c=-ln q, 0.25'lik dilimlerle)
    D={0:1.0}
    for S,p,q in zip(sets,ps,qs):
        N=collections.defaultdict(float)
        for j in S:
            c=int(round(-math.log(max(q[j],1e-4))/step))
            for k,v in D.items(): N[k+c]+=v*p[j]
        D=N
    th=T/step; return sum(v for k,v in D.items() if k>=th)
def cands(p,q):
    o=list(np.argsort(-p)); fav=int(np.argmax(q)); out=[]
    for k in range(1,min(7,len(p)+1)):
        out.append(tuple(o[:k]))
        nf=[x for x in o if x!=fav][:k]
        if len(nf)==k: out.append(tuple(nf))
    return list(dict.fromkeys(out))
def opt10(ps,qs,budget=144):
    C=[cands(p,q) for p,q in zip(ps,qs)]
    cp0,_=opt(ps,budget,1,1); cur=[tuple(int(x) for x in np.argsort(-p)[:len(s)]) for p,s in zip(ps,cp0)]
    for i in range(6):
        if cur[i] not in C[i]: C[i].append(cur[i])
    best=(score(cur,ps,qs),cur)
    for it in range(6):
        imp=False
        for i in range(6):
            for s in C[i]:
                t=list(best[1]); t[i]=s
                if math.prod(len(x) for x in t)>budget or sum(len(x)==1 for x in t)!=1: continue
                v=score(t,ps,qs)
                if v>best[0]+1e-12: best=(v,t); imp=True
        if not imp: break
    return [set(x) for x in best[1]], best[0]
res={}
for nm in ('şimdiki','10 bin hedefli'):
    n=cost=pay=0; W=[]; H=collections.Counter(); favin=favn=0
    for (d,c,last),py in PAY.items():
        ks=[(d,c,k) for k in range(last-5,last+1)]
        if not all(k in IX for k in ks) or c=='izmir': continue
        ps=[P[IX[k]] for k in ks]; qs=[Q[IX[k]] for k in ks]
        if nm=='şimdiki': cp,kb=opt(ps,144,1,1)
        else: cp,_=opt10(ps,qs); kb=math.prod(len(x) for x in cp)
        h=sum(R[IX[k]]['y'] in cp[i] for i,k in enumerate(ks)); H[h]+=1; n+=1; cost+=kb*1.25
        favin+=sum(int(np.argmax(qs[i])) in cp[i] for i in range(6)); favn+=6
        if h==6: pay+=py; W.append(round(py))
    print(f"{nm:15s} altılı {n} 6/6 {H[6]} 5/6 {H[5]} favori kuponda %{100*favin/favn:.0f}  ikramiye {pay:,.0f} maliyet {cost:,.0f} net {pay-cost:+,.0f}  10bin+ tutan {sum(w>=10000 for w in W)}  {sorted(W)}",flush=True)
