import pickle,collections
R=pickle.load(open('R.pkl','rb'))
def sh(x,L): return x['agf']/sum(y['agf'] for y in L)
print("Puan sıramızda 2-5. atlar, AGF değişimine göre (10:00'dan yarışa):")
for lab,f in [('AGF 3+ puan düştü',lambda x:x['dagf']<=-3),('AGF ±3 içinde',lambda x:-3<x['dagf']<3),('AGF 3+ puan yükseldi',lambda x:x['dagf']>=3)]:
    n=w=e=0
    for L in R.values():
        for x in L:
            if 2<=x['rk']<=5 and f(x): n+=1; w+=x['win']; e+=sh(x,L)
    print(f"  {lab:22s} {n:3d} at, kazanan {w:2d} (%{100*w/max(n,1):.0f}), gelmeme %{100-100*w/max(n,1):.0f}; son AGF'ye göre beklenen kazanma {e:.1f}")
print("1. atımız (dışlama adayı), AGF değişimine göre:")
for lab,f in [('AGF 3+ puan düştü',lambda x:x['dagf']<=-3),('diğer',lambda x:x['dagf']>-3)]:
    n=w=e=0
    for L in R.values():
        for x in L:
            if x['rk']==1 and f(x): n+=1; w+=x['win']; e+=sh(x,L)
    print(f"  {lab:22s} {n:3d} at, kazanan {w}, beklenen {e:.1f}")
print("Kırılımlar – her koşuda AGF'si en çok yükselen at:")
for k in ('city','surf','breed','sex','typ','dist'):
    C=collections.defaultdict(lambda:[0,0,0.0])
    for L in R.values():
        t=max(L,key=lambda x:x['dagf']); c=C[t[k]]; c[0]+=1; c[1]+=t['win']; c[2]+=sh(t,L)
    print('  '+k+': '+'; '.join(f"{v} {a[1]}/{a[0]} (bekl. {a[2]:.1f})" for v,a in sorted(C.items(),key=lambda z:-z[1][0])))
