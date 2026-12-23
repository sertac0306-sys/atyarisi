exec(open("bt3.py").read().split("\nout=[]\n")[0])
import os, sys
sys.path.insert(0,'/home/claude/atyarisi'); from app.tjk import csvparse
for d,r in zip(data,R): d['nms']=[csvparse.norm(x['nm']) for x in r['rows']]
GN={}
for fn in os.listdir('csv'):
    day,c=fn[:-4].split('_')
    try: cd=csvparse.parse(open('csv/'+fn,encoding='utf-8',errors='replace').read(),'results')
    except Exception: continue
    for rc in cd.races: GN[(day,c,rc.no)]={csvparse.norm(csvparse.split_name(a.name)[0]):a.ganyan for a in rc.runners}
def gq(d):
    m=GN.get((str(d['date']),d['city'],d['k'])) or {}
    g=np.array([m.get(n) or 60.0 for n in d['nms']],float)
    q=(1/g)/(1/g).sum(); return g,q
def deger(cp,ps,qs,gs,gmin,r,maxn=6):
    cp=[set(s) for s in cp]; n=0
    for i,(s,p,q,g) in enumerate(zip(cp,ps,qs,gs)):
        if len(s)<2 or n>=maxn: continue
        order=list(np.argsort(-p)); top5=order[:5]
        cand=[j for j in top5 if j not in s and g[j]>=gmin and p[j]/q[j]>=r]
        if not cand: continue
        j=max(cand,key=lambda j:p[j]/q[j])
        drop=min((x for x in s if x!=order[0]),key=lambda x:p[x])
        if p[drop]/q[drop]<p[j]/q[j] and g[drop]<gmin: s.discard(drop); s.add(j); n+=1
    return cp
V={'şimdiki (1-3 tek, 180 TL)':dict(mt=3,mn=1),
   '360 TL, 1-3 tek':dict(mt=3,mn=1,b=288),
   '360 TL, 1-3 tek + değer (≥8, 2×)':dict(mt=3,mn=1,b=288,g=8,r=2.0),
   '270 TL, 1-3 tek':dict(mt=3,mn=1,b=216),
   'değer: ganyan≥8, bizim şans ≥1,5×piyasa':dict(mt=3,mn=1,g=8,r=1.5),
   'değer: ganyan≥8, ≥2×piyasa':dict(mt=3,mn=1,g=8,r=2.0),
   'değer: ganyan≥6, ≥1,5×piyasa':dict(mt=3,mn=1,g=6,r=1.5),
   'değer: ganyan≥5, ≥1,3×piyasa':dict(mt=3,mn=1,g=5,r=1.3),
   'en fazla 1 tek':dict(mt=1,mn=0),
   'en fazla 1 tek + değer (≥8, 1,5×)':dict(mt=1,mn=0,g=8,r=1.5),
   'teksiz':dict(mt=0,mn=0),
   'teksiz + değer (≥8, 1,5×)':dict(mt=0,mn=0,g=8,r=1.5),
   'teksiz + değer (≥6, 1,5×)':dict(mt=0,mn=0,g=6,r=1.5)}
res={k:dict(n=0,cost=0,pay=0,w=[],h5=0,legs=0,mid=0,midw=0) for k in V}
for (day,c,bet),a in A.items():
    if not a['legs'] or a['pay'] is None: continue
    ks=by.get((c,day),{})
    if not all(k in ks for k,_ in a['legs']): continue
    rs=[ks[k] for k,_ in a['legs']]; ps=[P['new'][id(d)] for d in rs]
    G=[gq(d) for d in rs]; gs=[x[0] for x in G]; qs=[x[1] for x in G]
    for k,v in V.items():
        cp,kb=opt(ps,v.get('b',144),v['mt'],v['mn'])
        if 'g' in v: cp=deger(cp,ps,qs,gs,v['g'],v['r'])
        hits=[d['y'] in cp[i] for i,d in enumerate(rs)]; r=res[k]
        r['n']+=1; r['cost']+=kb*1.25; r['legs']+=sum(hits); r['h5']+=sum(hits)==5
        if all(hits): r['pay']+=a['pay']; r['w'].append(f"{c[:3]} {day[5:]} {a['pay']:,.0f}")
        for i,d in enumerate(rs):
            if 5<=gs[i][d['y']]<=12: r['mid']+=1; r['midw']+=hits[i]
for k,r in res.items():
    print(f"{k:42s} 6/6 {len(r['w']):2d}  5/6 {r['h5']:2d}  ort.ayak {r['legs']/r['n']:.2f}  5-12 gny kazananı {r['midw']}/{r['mid']} %{100*r['midw']/r['mid']:.0f}  ikramiye {r['pay']:9,.0f}  maliyet {r['cost']:7,.0f}  net {r['pay']-r['cost']:+9,.0f}")
    print('     ',r['w'])
