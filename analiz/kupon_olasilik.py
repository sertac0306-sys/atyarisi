import pickle, datetime as dt, collections, numpy as np, sys
sys.path.insert(0,'.')
from app import puan
R=pickle.load(open('engine/races.pkl','rb'))
G=collections.defaultdict(dict)
for r in R:
    if r['date']<dt.date(2026,3,1): continue
    h=[x for x in r['h'] if x.get('pos')]
    if len(h)<5 or sum(x['pos']==1 for x in h)!=1: continue
    P=puan.race_puan([dict(no=x['no'],name=x['nm'],hp=x['hp'],kg=x['kg'],jockey=x['jok']) for x in h],r['date'],r['dist'],r['surf'],r['city'])
    s=np.array([P[x['no']] for x in h])**1.3; p=s/s.sum(); o=np.argsort(-p)
    G[(r['date'],r['city'])][r['k']]=(p[o[:3]].sum(), [x['pos'] for x in h].index(1) in o[:3])
rows=[]
for k,g in G.items():
    ks=sorted(g)
    if len(ks)<6: continue
    B=[g[x] for x in ks[-6:]]
    rows.append((np.prod([b[0] for b in B]), sum(b[1] for b in B)))
x=np.array([r[0] for r in rows]); y=np.array([r[1] for r in rows])
print('altılı',len(rows))
for lo,hi in [(0,.01),(.01,.02),(.02,.04),(.04,.08),(.08,1)]:
    m=(x>=lo)&(x<hi)
    if m.sum(): print(f'tahmini 6/6 ihtimali (her ayak ilk3) %{100*lo:.0f}-{100*hi:.0f}: altılı {m.sum():3d}, gerçek 6/6 %{100*np.mean(y[m]==6):.1f}, 5+ %{100*np.mean(y[m]>=5):.0f}, ort ayak {y[m].mean():.2f}')
