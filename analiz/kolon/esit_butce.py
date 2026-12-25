exec(open('/home/claude/kolon/ek.py').read().split("V=[")[0])
def runb(budget,since=None,maxtek=1):
    n=cost=pay=h6=h5=0
    for (d,c,last),py in PAY.items():
        if since and d<since: continue
        ks=[(d,c,k) for k in range(last-5,last+1)]
        if not all(k in IX for k in ks): continue
        ii=[IX[k] for k in ks]
        if not all(i in by for i in ii): continue
        cp,kb,cv=opt2([P[i] for i in ii],budget=budget); h=sum(R[i]['y'] in cp[j] for j,i in enumerate(ii))
        n+=1;cost+=kb*1.25;h5+=h>=5
        if h==6: pay+=py;h6+=1
    print(f"puanla {budget} komb: ort {cost/n:.0f} TL 5+/6 {h5} 6/6 {h6} ikramiye {pay:,.0f} net {pay-cost:+,.0f}")
runb(864); runb(864,half)
