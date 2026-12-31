exec(open('/home/claude/kolon/ek.py').read().split("V=[")[0])
import json
M3=json.load(open('/home/claude/atyarisi/config/puan_v3.json')); M2=json.load(open('/home/claude/atyarisi/config/puan_v2.json'))
def sp(r,M,W): s=((r['X']-np.array(M['mu']))/np.array(M['sd']))@np.array(W); s=s-s.max(); e=np.exp(s); return e/e.sum()
P2={i:sp(r,M2,M2['w']) for i,r in enumerate(R) if r['c']=='izmir'}
P3={i:sp(r,M3,M3['w']['A' if r['breed']=='A' else 'I']) for i,r in enumerate(R) if r['c']=='izmir'}
def run(PP,budget,since=None,c0='izmir'):
    n=cost=pay=h5=0;W=[]
    for (d,c,last),py in PAY.items():
        if c!=c0 or (since and d<since): continue
        ks=[(d,c,k) for k in range(last-5,last+1)]
        if not all(k in IX for k in ks): continue
        ii=[IX[k] for k in ks]
        cp,kb,cv=opt2([PP[i] for i in ii],budget=budget)
        kb=math.prod(len(s) for s in cp); h=sum(R[i]['y'] in cp[j] for j,i in enumerate(ii))
        n+=1;cost+=kb*1.25;h5+=h==5
        if h==6: pay+=py;W.append(round(py))
    return n,cost,pay,h5,W
for since,lab in ((None,'Ağu–21 Ara'),(dt.date(2026,10,21),'son 2 ay')):
    for nm,PP in (('v2 (şu an)',P2),('v3',P3)):
        for b in (144,288):
            n,cost,pay,h5,W=run(PP,b,since)
            print(f"{lab:10s} {nm:10s} {b*1.25:4.0f} TL | {n} altılı 6/6 {len(W)} 5/6 {h5} net {pay-cost:+10,.0f} {sorted(W)}")
