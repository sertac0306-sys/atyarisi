src=open('kupon.py').read().split("for nm in (")[0]
src=src.replace("def opt(ps,budget=144):","def opt(ps,budget=144,mt=1,mn=1):").replace("if not 1<=sum(w==1 for w in ws)<=3: continue","if not mn<=sum(w==1 for w in ws)<=mt: continue")
exec(src)
import collections
P={i:OOF['ırk'][i] for i in range(len(R))}
Q={i:(1/r['g'])/(1/r['g']).sum() for i,r in enumerate(R)}
def ll(a,b,idx):
    s=0
    for i in idx:
        v=a*np.log(P[i])+b*np.log(Q[i]); v-=v.max(); p=np.exp(v); p/=p.sum(); s+=math.log(p[R[i]['y']])
    return s/len(idx)
days=sorted({r['d'] for r in R}); half=days[len(days)//2]
A=[i for i,r in enumerate(R) if r['d']<half]; B=[i for i,r in enumerate(R) if r['d']>=half]
grid=[(a,b) for a in np.arange(0,1.21,0.1) for b in np.arange(0,1.21,0.1)]
best=max(grid,key=lambda ab:ll(*ab,A)); print('ilk yarıda en iyi harman a=%.1f (bizim) b=%.1f (piyasa)'%best)
for nm,ab in (('bizim',(1,0)),('piyasa',(0,1)),('harman',best)): print(nm,'ikinci yarı LL %.4f'%ll(*ab,B))
full=max(grid,key=lambda ab:ll(*ab,range(len(R)))); print('tüm veride en iyi',full)
def blend(i,a,b):
    v=a*np.log(P[i])+b*np.log(Q[i]); v-=v.max(); p=np.exp(v); return p/p.sum()
for nm,ab in (('bizim',(1,0)),('piyasa',(0,1)),('harman',best)):
    C=collections.Counter(); n=cost=pay=0; W=[]
    for (d,c,last),py in PAY.items():
        ks=[(d,c,k) for k in range(last-5,last+1)]
        if not all(k in IX for k in ks) or c=='izmir': continue
        if d<half: continue
        cp,kb=opt([blend(IX[k],*ab) for k in ks],144,1,1); h=sum(R[IX[k]]['y'] in cp[i] for i,k in enumerate(ks))
        C[h]+=1; n+=1; cost+=kb*1.25
        if h==6: pay+=py; W.append(round(py))
    print(f"{nm:7s} ikinci yarı altılı {n}: 6/6 {C[6]} 5/6 {C[5]} (5+ %{100*(C[5]+C[6])/n:.0f}) ikramiye {pay:,.0f} maliyet {cost:,.0f} net {pay-cost:+,.0f} {sorted(W)}")
