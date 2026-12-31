import pickle,numpy as np,collections,math,datetime as dt
from scipy.optimize import minimize
A=pickle.load(open('ds.pkl','rb'))
mid=sorted(r['d'] for r in A)[len(A)//2]
G=collections.defaultdict(list)
for x in A: G[(x['d'],x['c'],x['k'])].append(x)
print(f"{len(A)} at, {len(G)} koşu (1 Kas–30 Ara; 16–21 Ara yok). Puanda 1. kazandı: %{100*np.mean([any(x['win'] and x['rk']==1 for x in L) for L in G.values()]):.1f}. İki dönem sınırı {mid}")
def row(lab,L,ind=2):
    if len(L)<30: print(' '*ind+f"{lab:44s} {len(L):5d} az"); return
    w=sum(x['win'] for x in L); e=sum(x['p3'] for x in L)
    a=[x for x in L if x['d']<mid]; b=[x for x in L if x['d']>=mid]
    r=lambda Q: sum(x['win'] for x in Q)/max(sum(x['p3'] for x in Q),1e-9)
    print(' '*ind+f"{lab:44s} {len(L):5d} at kaz {w:4d} %{100*w/len(L):4.1f} | puan beklentisi ×{w/e:4.2f} ({r(a):.2f}/{r(b):.2f})")
print("== bankocu stil etiketi ==")
for s in sorted({x['bk'].get('stil') for x in A if x['bk'].get('stil')}): row(s,[x for x in A if x['bk'].get('stil')==s])
print("== Kaçak puanı ==")
for lo,hi in ((80,101),(65,80),(50,65),(0,50)): row(f"kaçak {lo}-{hi-1}",[x for x in A if x['bk'].get('kacak') is not None and lo<=x['bk']['kacak']<hi])
print("== Sprint puanı ==")
for lo,hi in ((80,101),(50,80),(0,50)): row(f"sprint {lo}-{hi-1}",[x for x in A if x['bk'].get('sprint') is not None and lo<=x['bk']['sprint']<hi])
print("== Tempo tahmini × öne gidecek ==")
for t in sorted({x['tempo'] for x in A if x['tempo']}):
    T=[x for x in A if x['tempo']==t]; row(f"{t[:28]}: öne gidecek",[x for x in T if x['bk_on']]); row(f"{t[:28]}: diğer",[x for x in T if not x['bk_on']])
def dr(x): b=x['bk']; return (b['sabit_acilis']-b['sabit'])/b['sabit_acilis'] if b.get('sabit_acilis') and b.get('sabit') else None
print("== Sabit ganyan açılıştan değişim ==")
for lo,hi in ((0.4,1),(0.2,0.4),(0.0001,0.2),(-9,0)): row(f"düşüş {lo:.0%}..{hi:.0%}",[x for x in A if dr(x) is not None and lo<=dr(x)<hi])
row("açılış bilgisi yok",[x for x in A if dr(x) is None])
print("== bankocu modeli / bizim puan ==")
def ratio(x): return (x['bk'].get('bankocu_p') or 0)/100/max(x['p3'],1e-3)
for lo,hi in ((2,99),(1.3,2),(0.77,1.3),(0.5,0.77),(0,0.5)): row(f"oran {lo}-{hi}",[x for x in A if x['bk'].get('bankocu_p') is not None and lo<=ratio(x)<hi])
races=[]
for key,L in G.items():
    if sum(x['win'] for x in L)!=1 or any(x['bk'].get('bankocu_p') is None or not x['bk'].get('sabit') for x in L): continue
    races.append((key[0],np.array([[math.log(max(x['p3'],1e-4)),math.log(max(x['bk']['bankocu_p'],0.5)/100),math.log(1/x['bk']['sabit']),(dr(x) or 0),float(x['bk_on'] and 'Tek' in (x['tempo'] or '')),(x['bk'].get('kacak') or 40)/100] for x in L]),[x['win'] for x in L].index(True)))
def nll(b,R):
    s=0
    for d,F,y in R:
        z=F@b; z=z-z.max(); s-=z[y]-math.log(np.exp(z).sum())
    return s
days=sorted({r[0] for r in races})
print(f"\n== Kazananı tahmin (gün dışarıda bırakılarak; {len(races)} koşu; düşük iyi) ==")
for lab,mask in (('bizim puan',[1,0,0,0,0,0]),('bankocu modeli',[0,1,0,0,0,0]),('sabit ganyan',[0,0,1,0,0,0]),('bizim + bankocu',[1,1,0,0,0,0]),('bizim + sabit ganyan',[1,0,1,0,0,0]),('bizim + sabit düşüşü',[1,0,0,1,0,0]),('bizim + bankocu tek kaçak',[1,0,0,0,1,0]),('bizim + kaçak puanı',[1,0,0,0,0,1])):
    m=np.array(mask,float); tot=0
    for d in days:
        tr=[r for r in races if r[0]!=d]; te=[r for r in races if r[0]==d]
        b=minimize(lambda b:nll(b*m,tr),m.copy(),method='Nelder-Mead',options=dict(maxiter=3000)).x*m
        tot+=nll(b,te)
    bf=minimize(lambda b:nll(b*m,races),m.copy(),method='Nelder-Mead',options=dict(maxiter=3000)).x*m
    print(f"  {lab:28s} log-kayıp {tot:7.1f}  katsayılar {np.round(bf,2)}")
