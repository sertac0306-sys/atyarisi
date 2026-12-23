exec(open('analiz/kupon_olasilik2.py').read().split("rows=[]")[0])
from app.tjk import csvparse
import pickle
a,b=pickle.load(open('/tmp/ikr_ab.pkl','rb'))
GN={}
for fn in os.listdir('/home/claude/fit/csv'):
    day,c=fn[:-4].split('_')
    try: cd=csvparse.parse(open('/home/claude/fit/csv/'+fn,encoding='utf-8',errors='replace').read(),'results')
    except Exception: continue
    for rc in cd.races: GN[(day,c,rc.no)]={csvparse.norm(csvparse.split_name(x.name)[0]):x.ganyan for x in rc.runners}
NM={}
for r in R:
    if r['date']>=dt.date(2026,6,15): NM[(r['date'],r['city'],r['k'])]=[csvparse.norm(x['nm']) for x in r['h'] if x.get('pos')]
rows=[]
for (d,c),g in G.items():
    ks=sorted(g); pay=PAY.get((d.isoformat(),c))
    if len(ks)<6 or pay is None: continue
    ks=ks[-6:]; B=[g[x] for x in ks]; cp,kb,cv=opt([x[0] for x in B])
    Q=[]
    for k in ks:
        m=GN.get((d.isoformat(),c,k)) or {}; gg=np.array([m.get(n) or 60.0 for n in NM[(d,c,k)]]); Q.append((1/gg)/(1/gg).sum())
    # tutarsa ikramiye dağılımı: kupon kombinasyonları, bizim olasılıkla ağırlıklı
    legs=[[(B[i][0][j], math.log(Q[i][j])) for j in cp[i]] for i in range(6)]
    tot=0; big=0; lg=0
    for combo in itertools.product(*legs):
        w=math.prod(x[0] for x in combo); est=math.exp(a+b*(-sum(x[1] for x in combo)))
        tot+=w; big+=w*(est>=10000); lg+=w*math.log(est)
    h=sum(B[i][1] in cp[i] for i in range(6))
    rows.append(dict(cv=cv,h=h,pay=pay,cost=kb*1.25,p10=big/tot,med=math.exp(lg/tot)))
def rep(ad,sel):
    m=[r for r in rows if sel(r)]; w=[r for r in m if r['h']==6]; cost=sum(r['cost'] for r in m); pay=sum(r['pay'] for r in w)
    print(f"{ad:52s} oynanan {len(m):3d}  tuttu {len(w)}  ikramiyeler {[round(r['pay']) for r in w]}  maliyet {cost:,.0f}  net {pay-cost:+,.0f}")
q75=np.quantile([r['cv'] for r in rows],.75); q50=np.quantile([r['cv'] for r in rows],.5)
print('altılı',len(rows),'güçlü eşiği %.1f%%, orta eşiği %.1f%%' % (100*q75,100*q50))
rep('hepsini oyna',lambda r:True)
rep('yalnız güçlü',lambda r:r['cv']>=q75)
rep('güçlü veya orta',lambda r:r['cv']>=q50)
rep('tutarsa tahmini ikramiye ≥10 bin (hepsi)',lambda r:r['med']>=10000)
rep('güçlü + tahmini ikramiye ≥10 bin',lambda r:r['cv']>=q75 and r['med']>=10000)
rep('güçlü/orta + tahmini ikramiye ≥10 bin',lambda r:r['cv']>=q50 and r['med']>=10000)
rep('güçlü/orta + 10 bin üstü ihtimali ≥%50',lambda r:r['cv']>=q50 and r['p10']>=.5)
print('tutan kuponlarda tahmin vs gerçek ikramiye:',[(round(r['med']),round(r['pay'])) for r in rows if r['h']==6])
