import pickle, datetime as dt, collections, numpy as np, sys, re, os, math, itertools
sys.path.insert(0,'.')
from app import puan
from app.tjk.cities import BY_SLUG
R=pickle.load(open('engine/races.pkl','rb'))
PAY={}
for fn in os.listdir('/home/claude/fit/csv'):
    day,c=fn[:-4].split('_'); t=open('/home/claude/fit/csv/'+fn,encoding='utf-8',errors='replace').read()
    m=re.findall(r"6'LI GANYAN\([^)]*\)\s*:([\d.]+,\d\d) TL",t)
    if m: PAY[(day,c)]=float(m[-1].replace('.','').replace(',','.'))
G=collections.defaultdict(dict)
for r in R:
    if r['date']<dt.date(2026,6,15): continue
    h=[x for x in r['h'] if x.get('pos')]
    if len(h)<4 or sum(x['pos']==1 for x in h)!=1: continue
    P=puan.race_puan([dict(no=x['no'],name=x['nm'],hp=x['hp'],kg=x['kg'],jockey=x['jok']) for x in h],r['date'],r['dist'],r['surf'],r['city'])
    s=np.array([P[x['no']] for x in h])**1.3; p=s/s.sum()
    G[(r['date'],r['city'])][r['k']]=(p,[x['pos'] for x in h].index(1))
def opt(ps,budget=144,max_tek=3,min_tek=1):
    cum=[np.cumsum(np.sort(p)[::-1])[:8] for p in ps]; best=None
    for ws in itertools.product(*[range(1,len(c)+1) for c in cum]):
        if math.prod(ws)>budget: continue
        nt=sum(w==1 for w in ws)
        if not min_tek<=nt<=max_tek: continue
        cv=math.prod(c[w-1] for c,w in zip(cum,ws))
        if best is None or cv>best[0]: best=(cv,ws)
    return [set(np.argsort(-p)[:w]) for p,w in zip(ps,best[1])], math.prod(best[1]), best[0]
rows=[]
for (d,c),g in G.items():
    ks=sorted(g); pay=PAY.get((d.isoformat(),c))
    if len(ks)<6 or pay is None: continue
    B=[g[x] for x in ks[-6:]]; cp,kb,cv=opt([b[0] for b in B])
    h=sum(b[1] in cp[i] for i,b in enumerate(B))
    rows.append((cv,h,pay,kb*1.25))
x=np.array([r[0] for r in rows]); print('altılı (son altılı, ikramiyesi bilinen)',len(rows))
q=np.quantile(x,[0,.25,.5,.75,1])
for i in range(4):
    m=[r for r in rows if q[i]<=r[0]<=q[i+1]]
    w=[r for r in m if r[1]==6]; cost=sum(r[3] for r in m); pay=sum(r[2] for r in w)
    print(f'kuponun tahmini tutma ihtimali %{100*q[i]:.1f}-%{100*q[i+1]:.1f}: altılı {len(m)}, gerçek tuttu {len(w)} (%{100*len(w)/len(m):.1f}), 5/6 %{100*np.mean([r[1]==5 for r in m]):.0f}, ortalama ikramiye (tutanlar) {pay/max(len(w),1):,.0f}, maliyet {cost:,.0f}, ikramiye {pay:,.0f}, net {pay-cost:+,.0f}')
