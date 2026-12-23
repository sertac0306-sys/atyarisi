import pickle, datetime as dt, collections, numpy as np, sys
sys.path.insert(0,'.')
from app import puan
R=pickle.load(open('engine/races.pkl','rb'))
G=collections.defaultdict(dict)
for r in R:
    if r['date']<dt.date(2026,3,1): continue
    h=[x for x in r['h'] if x.get('pos')]
    if len(h)<5 or sum(x['pos']==1 for x in h)!=1: continue
    run=[dict(no=x['no'],name=x['nm'],hp=x['hp'],kg=x['kg'],jockey=x['jok']) for x in h]
    P=puan.race_puan(run,r['date'],r['dist'],r['surf'],r['city'])
    o=sorted(h,key=lambda x:-P[x['no']]); pos=[x['pos'] for x in o]
    G[(r['date'],r['city'])][r['k']]=dict(w3=1 in pos[:3], w1=pos[0]==1, f3=pos[0]<=3, ii=sum(p<=3 for p in pos[:3]))
pickle.dump(dict(G),open('/tmp/gunform.pkl','wb'))
rows=[]
for k,g in G.items():
    ks=sorted(g)
    if len(ks)<9: continue
    A=[g[x] for x in ks[:-6]]; B=[g[x] for x in ks[-6:]]
    rows.append(dict(A_w3=np.mean([x['w3'] for x in A]),A_f3=np.mean([x['f3'] for x in A]),A_ii=np.mean([x['ii'] for x in A]),A_w1=np.mean([x['w1'] for x in A]),
                     B_leg=sum(x['w3'] for x in B), B_w1=np.mean([x['w1'] for x in B])))
print('gün (2. altılısı olan)',len(rows))
y=np.array([r['B_leg'] for r in rows]); print('2. altılıda kazananın ilk 3ümüzde olduğu ayak sayısı ortalaması %.2f / 6; 5+ ayak %%%.0f' % (y.mean(),100*np.mean(y>=5)))
rng=np.random.default_rng(1)
for a,ad in [('A_w3','önceki koşularda kazanan ilk 3 atımızda'),('A_f3','1. atımız ilk 3e girdi'),('A_ii','ilk 3 atımızdan kaçı ilk 3e girdi'),('A_w1','1. atımız kazandı')]:
    x=np.array([r[a] for r in rows]); c=np.corrcoef(x,y)[0,1]
    p=np.mean([abs(np.corrcoef(x,rng.permutation(y))[0,1])>=abs(c) for _ in range(3000)])
    q=np.quantile(x,[1/3,2/3]); lo,hi=x<=q[0],x>q[1]
    print(f'{ad:42s} kor {c:+.3f} (tesadüf ihtimali {p:.2f}) | kötü günler: 2. altılı ort {y[lo].mean():.2f} ayak, 5+ %{100*np.mean(y[lo]>=5):.0f} | iyi günler: {y[hi].mean():.2f} ayak, 5+ %{100*np.mean(y[hi]>=5):.0f}')
