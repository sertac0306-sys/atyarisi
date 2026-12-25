import pickle,numpy as np,math,collections,itertools,datetime as dt
src=open('/home/claude/seg/kurgu.py').read()
exec(src.split('def Pc')[0].split("months=sorted")[0])
P=OOF['ırk']
exec(src[src.index('def opt2'):src.index('def run(')])
BUYUK={'istanbul','ankara','izmir','bursa','adana','kocaeli'}
rows=pickle.load(open('/home/claude/kolon/rows2.pkl','rb'))
by=collections.defaultdict(list)
for x in rows: by[x['race']].append(x)
def F(x,v):
    if v=='q30': return x['kol_formbuyuk_30'] if x['c'] in BUYUK else x['kol_30']
    if v=='q120': return x['kol_formbuyuk_120'] if x['c'] in BUYUK else x['kol_120']
    return x[v]
VAR={'kol_30':'Kolon 30 gün','kol_120':'Kolon 120 gün','q30':'Kaliteli kolon 30 gün','q120':'Kaliteli kolon 120 gün'}
races=sorted(by,key=lambda i:R[i]['d']); half_d=R[races[len(races)//2]]['d']
def fitb(v):
    best=(0,-1e18)
    for b in np.arange(0,0.41,0.02):
        ll=0
        for i in races:
            if R[i]['d']>=half_d: continue
            L=by[i]; q=P[i]*np.exp(b*np.array([F(x,v) for x in L])); q/=q.sum(); ll+=math.log(q[R[i]['y']])
        if ll>best[1]: best=(b,ll)
    return best[0]
def llte(v,b):
    t=0
    for i in races:
        if R[i]['d']<half_d: continue
        L=by[i]; q=P[i]*np.exp(b*np.array([F(x,v) for x in L])); q/=q.sum(); t+=math.log(q[R[i]['y']])
    return t
print('2. yarı LL, yalnız puan:',round(llte('kol_30',0),1))
BS={}
for v in VAR: BS[v]=fitb(v); print(f"{VAR[v]:24s} katsayı {BS[v]:.2f}  2. yarı LL {llte(v,BS[v]):.1f}")
def getp(v,b):
    def g(i):
        if b==0 or i not in by: return P[i]
        q=P[i]*np.exp(b*np.array([F(x,v) for x in by[i]])); return q/q.sum()
    return g
def run(getp,since=None):
    S=collections.defaultdict(lambda: dict(n=0,cost=0,pay=0,h5=0,h6=0,legs=0,W=[]))
    for (d,c,last),py in PAY.items():
        if since and d<since: continue
        ks=[(d,c,k) for k in range(last-5,last+1)]
        if not all(k in IX for k in ks): continue
        ii=[IX[k] for k in ks]
        if not all(i in by for i in ii): continue
        cp,kb,cv=opt2([getp(i) for i in ii]); h=sum(R[i]['y'] in cp[j] for j,i in enumerate(ii))
        for key in (c,'TÜMÜ'):
            s=S[key]; s['n']+=1; s['cost']+=kb*1.25; s['h5']+=h>=5; s['legs']+=h
            if h==6: s['pay']+=py; s['h6']+=1; s['W'].append(round(py))
    return S
for since,lab in ((None,'TÜM DÖNEM (Ağu–21 Ara)'),(half_d,f'YALNIZ 2. YARI ({half_d:%d.%m}–21.12, katsayının öğrenilmediği dönem)')):
    print('\n=========',lab,'=========')
    res={'Şu anki (puan)':run(getp('kol_30',0),since)}
    for v in VAR: res[VAR[v]]=run(getp(v,BS[v]),since)
    cities=sorted(res['Şu anki (puan)'],key=lambda c:(c!='TÜMÜ',-res['Şu anki (puan)'][c]['n']))
    for c in cities:
        print(f"-- {c.upper()} ({res['Şu anki (puan)'][c]['n']} altılı)")
        for nm,S in res.items():
            s=S[c]; print(f"   {nm:24s} ayak %{100*s['legs']/6/s['n']:.1f}  5+/6 {s['h5']:3d}  6/6 {s['h6']:2d}  ikramiye {s['pay']:>9,.0f}  net {s['pay']-s['cost']:>+9,.0f}  {sorted(s['W'])}")
