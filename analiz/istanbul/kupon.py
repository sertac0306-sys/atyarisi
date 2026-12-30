exec(open('/home/claude/kolon/ek.py').read().split("V=[")[0])
Qs={nm:pickle.load(open(f'/home/claude/ist/Q_{nm}.pkl','rb')) for nm in ('duz_0.5','duz+ek_0.5')}
def run(getp,budget,since=None):
    n=cost=pay=h5=0;W=[]
    for (d,c,last),py in PAY.items():
        if c!='istanbul' or (since and d<since): continue
        ks=[(d,c,k) for k in range(last-5,last+1)]
        if not all(k in IX for k in ks): continue
        ii=[IX[k] for k in ks]
        cp,kb,cv=opt2([getp(i) for i in ii],budget=budget)
        kb=math.prod(len(s) for s in cp); h=sum(R[i]['y'] in cp[j] for j,i in enumerate(ii))
        n+=1;cost+=kb*1.25;h5+=h==5
        if h==6: pay+=py;W.append(round(py))
    return n,cost,pay,h5,W
for since,lab in ((None,'Ağu–21 Ara'),(half,'9 Eki–21 Ara')):
    print('=====',lab)
    for nm,g in (('şu anki puan',lambda i:P[i]),('İstanbul modeli',lambda i:Qs['duz_0.5'].get(i,P[i])),('İst.+derece/kolon',lambda i:Qs['duz+ek_0.5'].get(i,P[i]))):
        for b,tl in ((144,180),(216,270),(288,360),(432,540)):
            n,cost,pay,h5,W=run(g,b,since)
            print(f"{nm:18s} {tl:3d} TL | {n} altılı 6/6 {len(W):2d} 5/6 {h5:3d} maliyet {cost:8,.0f} ikramiye {pay:10,.0f} net {pay-cost:+10,.0f} {sorted(W)}")
