import pickle,numpy as np,math,collections
from scipy.optimize import minimize
OUT,G=pickle.load(open('ds.pkl','rb'))
for o in OUT:
    H=o['H']; ta=sum((h['agf1'] or 0) for h in H) or 1; tp=sum(h['p'] for h in H) or 1; tm=sum((h['m1'] or 0) for h in H) or 1
    for h in H:
        h['ea']=(h['agf1'] or 0.1)/ta; h['ep']=max(h['p'],1e-3)/tp
        h['gap']=(h['m1'] or 0)*100/tm-(h['agf1'] or 0)*100/ta
        h['gap0']=(h['m0'] or 0)-(h['agf0'] or 0)
        h['dm']=(h['m1'] or 0)-(h['m0'] or 0); h['da']=(h['agf1'] or 0)-(h['agf0'] or 0)
        h['ratio']=(h['m1'] or 0)/max(h['agf1'] or 0.1,0.1)
        h['dc']=(h['c1'] or 0)-(h['c0'] or 0)
A=[(o,h) for o in OUT for h in o['H']]
def row(lab,L):
    if len(L)<8: print(f"  {lab:38s} {len(L):4d} az"); return
    w=sum(h['win'] for o,h in L); ea=sum(h['ea'] for o,h in L); ep=sum(h['ep'] for o,h in L)
    roi=sum((h['ganyan'] or 0) for o,h in L if h['win'])/len(L)
    print(f"  {lab:38s} {len(L):4d} at kaz {w:3d} %{100*w/len(L):4.1f} | AGF beklentisi ×{w/ea:4.2f} | puan beklentisi ×{w/ep:4.2f} | ganyan {roi:.2f}")
print(f"{len(OUT)} koşu, {len(A)} at (24–30 Aralık)\n== Müşterek ikili payı − AGF (son kayıt) ==")
for lo,hi in ((10,99),(5,10),(2,5),(-2,2),(-5,-2),(-99,-5)): row(f"fark {lo}..{hi}",[x for x in A if lo<=x[1]['gap']<hi])
print("== Müşterek ikili payında gün içi değişim ==")
for lo,hi in ((3,99),(1,3),(-1,1),(-3,-1),(-99,-3)): row(f"ikili değişim {lo}..{hi}",[x for x in A if lo<=x[1]['dm']<hi])
print("== AGF'de gün içi değişim ==")
for lo,hi in ((3,99),(1,3),(-1,1),(-3,-1),(-99,-3)): row(f"AGF değişim {lo}..{hi}",[x for x in A if lo<=x[1]['da']<hi])
print("== Sabahki fark (ikili − AGF, ilk kayıt) ==")
for lo,hi in ((5,99),(-5,5),(-99,-5)): row(f"sabah fark {lo}..{hi}",[x for x in A if lo<=x[1]['gap0']<hi])
print("== İkili/AGF oranı (AGF ≥ %3) ==")
for lo,hi in ((1.5,99),(1.1,1.5),(0.9,1.1),(0,0.9)): row(f"oran {lo}..{hi}",[x for x in A if (x[1]['agf1'] or 0)>=3 and lo<=x[1]['ratio']<hi])
print("== Para giriyor: ikili ve AGF ikisi de yükseldi ==")
row("ikisi de +1 ve üstü",[x for x in A if x[1]['dm']>=1 and x[1]['da']>=1])
row("ikisi de −1 ve altı",[x for x in A if x[1]['dm']<=-1 and x[1]['da']<=-1])
# conditional logit LOO by day
races=[]
for o in OUT:
    H=o['H']; y=[h['win'] for h in H]
    if sum(y)!=1: continue
    races.append((o['date'],np.array([[math.log(h['ea']),math.log(h['ep']),h['gap']/10,h['dm']/5,h['da']/5,h['gap0']/10] for h in H]),y.index(True)))
FN=['log AGF','log puan','fark','ikili değişim','AGF değişim','sabah fark']
def nll(b,R,mask):
    s=0
    for d,F,y in R:
        z=F@(b*mask); z-=z.max(); s-=z[y]-math.log(np.exp(z).sum())
    return s
days=sorted({r[0] for r in races})
print(f"\n== Kazananı tahmin (gün dışarıda bırakılarak, {len(races)} koşu; düşük log-kayıp iyi) ==")
for lab,mask in (('sadece AGF',[1,0,0,0,0,0]),('AGF + puan',[1,1,0,0,0,0]),('AGF + puan + fark',[1,1,1,0,0,0]),('AGF + puan + ikili değişim',[1,1,0,1,0,0]),('AGF + puan + AGF değişim',[1,1,0,0,1,0]),('AGF + puan + sabah fark',[1,1,0,0,0,1]),('hepsi',[1]*6)):
    mask=np.array(mask,float); tot=0
    for d in days:
        tr=[r for r in races if r[0]!=d]; te=[r for r in races if r[0]==d]
        b=minimize(lambda b:nll(b,tr,mask)+0.5*((b*mask)[2:]**2).sum(),mask.copy(),method='Nelder-Mead',options=dict(maxiter=3000)).x
        tot+=nll(b,te,mask)
    bf=minimize(lambda b:nll(b,races,mask),mask.copy(),method='Nelder-Mead',options=dict(maxiter=3000)).x*mask
    print(f"  {lab:30s} log-kayıp {tot:.1f}   katsayılar {dict((k,round(v,2)) for k,v in zip(FN,bf) if v)}")
pickle.dump(OUT,open('ds2.pkl','wb'))
