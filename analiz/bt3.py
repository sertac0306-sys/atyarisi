exec(open('bt2.py').read().split("out=[];bad=0")[0])
import math,itertools
def opt(ps,budget,max_tek,min_tek=1):
    cum=[np.cumsum(np.sort(p)[::-1])[:8] for p in ps]; best=None
    for ws in itertools.product(*[range(1,len(c)+1) for c in cum]):
        if math.prod(ws)>budget: continue
        nt=sum(w==1 for w in ws)
        if not min_tek<=nt<=max_tek: continue
        cv=math.prod(c[w-1] for c,w in zip(cum,ws))
        if best is None or cv>best[0]: best=(cv,ws)
    return [set(np.argsort(-p)[:w]) for p,w in zip(ps,best[1])], math.prod(best[1])
out=[]
for (day,c,bet),a in A.items():
    if not a['legs'] or a['pay'] is None: continue
    ks=by.get((c,day),{})
    if not all(k in ks for k,_ in a['legs']): continue
    rs=[ks[k] for k,_ in a['legs']]; ps=[P['new'][id(d)] for d in rs]
    row=[day,c,a['pay']]
    for b,mt in ((288,1),(160,1),(160,3)):
        cp,kb=opt(ps,b,mt); h=sum(d['y'] in cp[i] for i,d in enumerate(rs)); row+= [h,kb*1.25,sum(len(x)==1 for x in cp)]
    out.append(row)
print('altılı',len(out))
for j,lab in ((3,'360 TL, 1 tek'),(6,'200 TL, 1 tek'),(9,'200 TL, 1-3 tek')):
    w=[o for o in out if o[j]==6]; cost=sum(o[j+1] for o in out)
    print(f"{lab:16s} tuttu {len(w)}  ikramiye {sum(o[2] for o in w):,.0f}  maliyet {cost:,.0f}  net {sum(o[2] for o in w)-cost:,.0f}  5/6 {sum(o[j]==5 for o in out)}  çok tekli kupon {sum(o[j+2]>1 for o in out)}")
    print('   ',[(o[0],o[1],round(o[2])) for o in w])
