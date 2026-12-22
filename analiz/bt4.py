exec(open("bt2.py").read().split("out=[];bad=0")[0]); import math
def shp(ps,shape):  # shape: genişlikler büyükten küçüğe, 1'ler tek; tekler en yüksek favori olasılıklı ayaklar
    nt=shape.count(1); fav=sorted(range(6),key=lambda i:-ps[i].max()); tek=fav[:nt]
    rest=sorted([i for i in range(6) if i not in tek],key=lambda i:-np.sort(ps[i])[-4:].sum())
    w={i:1 for i in tek}; w.update(zip(rest,[x for x in shape if x>1]))
    return [set(np.argsort(-ps[i])[:w[i]]) for i in range(6)]
def esnek(ps):  # 2. tek yalnız ikinci favori %45 üstüyse; yoksa 1 tek + 4-3-3-2-2
    top=sorted([p.max() for p in ps],reverse=True)
    return shp(ps,[1,1,5,4,4,2] if top[1]>=0.45 else [1,4,3,3,2,2])
S={'1 tek + 4-4-3-3-2 (360 TL)':[1,4,4,3,3,2],'1 tek + 4-3-3-2-2 (180 TL)':[1,4,3,3,2,2],'1 tek + 4-4-2-2-2 (160 TL)':[1,4,4,2,2,2],
   '2 tek + 4-4-3-3 (180 TL)':[1,1,4,4,3,3],'2 tek + 5-4-4-2 (200 TL)':[1,1,5,4,4,2],'3 tek + 5-5-5 (156 TL)':[1,1,1,5,5,5]}
res={k:[0,0,0,[]] for k in list(S)+['esnek: 2. tek favori ≥%45 ise']}
for (day,c,bet),a in A.items():
    if not a['legs'] or a['pay'] is None: continue
    ks=by.get((c,day),{})
    if not all(k in ks for k,_ in a['legs']): continue
    rs=[ks[k] for k,_ in a['legs']]; ps=[P['new'][id(d)] for d in rs]
    for k in res:
        cp=esnek(ps) if k.startswith('esnek') else shp(ps,S[k]); kb=math.prod(len(x) for x in cp)
        h=sum(d['y'] in cp[i] for i,d in enumerate(rs)); r=res[k]; r[1]+=kb*1.25; r[2]+=h==5
        if h==6: r[0]+=a['pay']; r[3].append(f"{c} {day[5:]}")
for k,(pay,cost,h5,w) in res.items(): print(f"{k:34s} tuttu {len(w):2d}  ikramiye {pay:9,.0f}  maliyet {cost:7,.0f}  net {pay-cost:9,.0f}  5/6 {h5}")
