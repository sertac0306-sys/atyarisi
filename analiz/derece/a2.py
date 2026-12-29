import pickle,collections,numpy as np,datetime as dt
from scipy.optimize import minimize
D=pickle.load(open('ds6.pkl','rb')); half=dt.date(2026,10,9)
G=collections.defaultdict(list)
for x in D: G[x['race']].append(x)
def feats(x): return np.array([x['bt_rk']==1, (x['bt_z'] or 0), x['bt_c_rk']==1],float)
races=[(L[0]['d'],np.log(np.array([max(x['p'],1e-4) for x in L])),np.array([feats(x) for x in L]),np.array([x['win'] for x in L],float)) for L in G.values() if sum(x['win'] for x in L)==1]
def nll(b,R,mask):
    s=0
    for d,lp,F,y in R:
        z=lp+F@ (b*mask); z-=z.max(); s-= (z@y) - np.log(np.exp(z).sum())
    return s
A=[r for r in races if r[0]<half]; B=[r for r in races if r[0]>=half]
for mask,lab in ((np.array([1,0,0]),'derece 1.'),(np.array([1,1,0]),'derece 1. + z'),(np.array([0,0,1]),'şehirde derece 1.'),(np.array([1,1,1]),'hepsi')):
    res=minimize(lambda b:nll(b,A,mask),np.zeros(3),method='Nelder-Mead'); b=res.x*mask
    print(f"{lab:20s} katsayı {np.round(b,3)} çarpan(1.) ×{np.exp(b[0]):.2f} | 2.yarı log-kayıp: eski {nll(np.zeros(3),B,mask):.1f} yeni {nll(b,B,mask):.1f}  (düşük iyi)")
# segment breakdown for rank1
print("\n=== Derecede 1. olan atlar, segment bazında (bizim beklentiye oran) ===")
R1=[x for x in D if x['bt_rk']==1]
def seg(name,key):
    print(name+':',end=' ')
    C=collections.defaultdict(list)
    for x in R1: C[key(x)].append(x)
    print(' | '.join(f"{k} {len(v)} ×{sum(x['win'] for x in v)/sum(x['p'] for x in v):.2f}" for k,v in sorted(C.items(),key=lambda t:-len(t[1])) if len(v)>=25))
seg('Şehir',lambda x:x['c']); seg('Pist',lambda x:x['surf']); seg('Irk',lambda x:x['breed'])
seg('Mesafe',lambda x:'kısa ≤1400' if x['dist']<=1400 else ('orta 1500-1900' if x['dist']<2000 else 'uzun 2000+'))
seg('Koşu türü',lambda x:x['tip']); seg('Cinsiyet',lambda x:x.get('cins'))
