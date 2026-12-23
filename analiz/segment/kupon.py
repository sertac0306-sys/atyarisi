import pickle, numpy as np, math, collections, itertools, re, os, datetime as dt
R=[r for r in pickle.load(open('races.pkl','rb')) if r['tip']!='diger']
OOF,_=pickle.load(open('oof.pkl','rb'))
IX={(r['d'],r['c'],r['k']):i for i,r in enumerate(R)}
PAY={}
for fn in os.listdir('/home/claude/fit/csv'):
    day,c=fn[:-4].split('_'); t=open('/home/claude/fit/csv/'+fn,encoding='utf-8',errors='replace').read()
    for m in re.finditer(r"6'LI GANYAN\([^)]*\)\s*:([\d.]+,\d\d) TL",t):
        hs=re.findall(r"^(\d+)\. Kosu",t[:m.start()],re.M)
        if hs: PAY[(dt.date.fromisoformat(day),c,int(hs[-1]))]=float(m[1].replace('.','').replace(',','.'))
def opt(ps,budget=144):
    cum=[np.cumsum(np.sort(p)[::-1])[:8] for p in ps]; best=None
    for ws in itertools.product(*[range(1,len(c)+1) for c in cum]):
        if math.prod(ws)>budget: continue
        if not 1<=sum(w==1 for w in ws)<=3: continue
        cv=math.prod(c[w-1] for c,w in zip(cum,ws))
        if best is None or cv>best[0]: best=(cv,ws)
    return [set(np.argsort(-p)[:w]) for p,w in zip(ps,best[1])], math.prod(best[1])
for nm in ('genel','ırk','ırk×tür','şehir×pist'):
    n=cost=pay=h5=0; W=[]
    for (d,c,last),py in PAY.items():
        ks=[(d,c,k) for k in range(last-5,last+1)]
        if not all(k in IX for k in ks) or c=='izmir': continue
        ps=[OOF[nm][IX[k]] for k in ks]; cp,kb=opt(ps); h=sum(R[IX[k]]['y'] in cp[i] for i,k in enumerate(ks))
        n+=1; cost+=kb*1.25; h5+=h==5
        if h==6: pay+=py; W.append(round(py))
    print(f"{nm:12s} altılı {n} tuttu {len(W)} 5/6 {h5} ikramiye {pay:,.0f} maliyet {cost:,.0f} net {pay-cost:+,.0f} {sorted(W)}")
