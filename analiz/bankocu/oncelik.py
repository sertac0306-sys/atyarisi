exec(open('/home/claude/bk/kupon.py').read().split("def run(")[0])
def run(sec,half=None):
    S=collections.defaultdict(lambda: dict(n=0,cost=0,pay=0,h6=0,W=[]))
    for (d,c,last),py in PAY.items():
        if half=='1' and d>=dt.date(2026,11,27) or half=='2' and d<dt.date(2026,11,27): continue
        Ls=[G.get((d,c,k)) for k in range(last-5,last+1)]
        if not all(Ls) or not all(sum(x['win'] for x in L)==1 for L in Ls): continue
        ps=[np.array([x['p3'] for x in L]) for L in Ls]; ps=[p/p.sum() for p in ps]
        cp=opt(ps)
        if sec:
            cands=[(j,i,x) for j,L in enumerate(Ls) for i,x in enumerate(L) if i not in cp[j] and (dr(x) or 0)>=0.4]
            for j,i in sec(cands,cp): cp[j]=cp[j]|{i}
        kb=math.prod(len(s) for s in cp); h=sum(any(Ls[j][i]['win'] for i in s) for j,s in enumerate(cp))
        for key in (c,'TÜMÜ'):
            s=S[key]; s['n']+=1; s['cost']+=kb*1.25
            if h==6: s['pay']+=py; s['h6']+=1; s['W'].append(round(py))
    return S
def topn(n,key):
    return lambda C,cp: [(j,i) for j,i,x in sorted(C,key=key,reverse=True)[:n]]
V={'en güçlü 1 at (düşüş × bizim şans)':topn(1,lambda t:(dr(t[2]) or 0)*t[2]['p3']),
   'en güçlü 2 at':topn(2,lambda t:(dr(t[2]) or 0)*t[2]['p3']),
   'en çok düşen 1 at':topn(1,lambda t:dr(t[2]) or 0),
   'puanda ilk 4 olanlar':lambda C,cp:[(j,i) for j,i,x in C if x['rk']<=4],
   'puanda ilk 4, en çok 2 at':lambda C,cp:[(j,i) for j,i,x in sorted([c for c in C if c[2]['rk']<=4],key=lambda t:dr(t[2]) or 0,reverse=True)[:2]],
   'bankocu şansı ≥%10':lambda C,cp:[(j,i) for j,i,x in C if (x['bk'].get('bankocu_p') or 0)>=10],
   'sadece 1–2 atlı ayaklara':lambda C,cp:[(j,i) for j,i,x in C if len(cp[j])<=2],
   'kaçak puanı ≥65':lambda C,cp:[(j,i) for j,i,x in C if (x['bk'].get('kacak') or 0)>=65]}
base={h:run(None,h) for h in (None,'1','2')}
print(f"{'kural':36s} | ort TL | 6/6 | net tüm | 27.11 öncesi | sonrası | ek tutanlar")
x=base[None]['TÜMÜ']; print(f"{'şu anki kupon':36s} | {x['cost']/x['n']:5.0f} | {x['h6']:2d} | {x['pay']-x['cost']:+9,.0f} | {base['1']['TÜMÜ']['pay']-base['1']['TÜMÜ']['cost']:+9,.0f} | {base['2']['TÜMÜ']['pay']-base['2']['TÜMÜ']['cost']:+9,.0f}")
for nm,f in V.items():
    r={h:run(f,h)['TÜMÜ'] for h in (None,'1','2')}; y=r[None]
    print(f"{nm:36s} | {y['cost']/y['n']:5.0f} | {y['h6']:2d} | {y['pay']-y['cost']:+9,.0f} | {r['1']['pay']-r['1']['cost']:+9,.0f} | {r['2']['pay']-r['2']['cost']:+9,.0f} | {sorted(set(y['W'])-set(x['W']))}")
