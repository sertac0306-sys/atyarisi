import pickle,math,itertools,collections,numpy as np,datetime as dt
A=pickle.load(open('/home/claude/bk/ds.pkl','rb')); PAY=pickle.load(open('/home/claude/bk/pay.pkl','rb'))
G=collections.defaultdict(list)
for x in A: G[(x['d'],x['c'],x['k'])].append(x)
def dr(x): b=x['bk']; return (b['sabit_acilis']-b['sabit'])/b['sabit_acilis'] if b.get('sabit_acilis') and b.get('sabit') else None
def mult(x):
    v=dr(x)
    if v is None: return 1.0
    return 1.63 if v>=0.4 else (1.38 if v>=0.2 else (1.09 if v>0 else 0.87))
def opt(ps,budget=144):
    order=[np.argsort(-p) for p in ps]; cum=[np.cumsum(p[o])[:8] for p,o in zip(ps,order)]; best=None
    for ws in itertools.product(*[range(1,len(c)+1) for c in cum]):
        if math.prod(ws)>budget or sum(w==1 for w in ws)!=1: continue
        cv=math.prod(c[w-1] for c,w in zip(cum,ws))
        if best is None or cv>best[0]: best=(cv,ws)
    return [set(o[:w]) for o,w in zip(order,best[1])]
def run(mode,c0=None,half=None):
    S=collections.defaultdict(lambda: dict(n=0,cost=0,pay=0,h6=0,W=[]))
    for (d,c,last),py in PAY.items():
        if half=='1' and d>=dt.date(2026,11,27) or half=='2' and d<dt.date(2026,11,27): continue
        Ls=[G.get((d,c,k)) for k in range(last-5,last+1)]
        if not all(Ls) or not all(sum(x['win'] for x in L)==1 for L in Ls): continue
        ps=[]
        for L in Ls:
            p=np.array([x['p3']*(mult(x) if mode=='carpan' else 1) for x in L]); ps.append(p/p.sum())
        cp=opt(ps)
        if mode=='ekle':
            cp=[s|{i for i,x in enumerate(L) if (dr(x) or 0)>=0.4} for s,L in zip(cp,Ls)]
        kb=math.prod(len(s) for s in cp); h=sum(any(Ls[j][i]['win'] for i in s) for j,s in enumerate(cp))
        for key in (c,'TÜMÜ'):
            s=S[key]; s['n']+=1; s['cost']+=kb*1.25
            if h==6: s['pay']+=py; s['h6']+=1; s['W'].append(round(py))
    return S
for half,lab in ((None,'1 Kas–30 Ara'),('1','27 Kas öncesi'),('2','27 Kas ve sonrası')):
    a=run(None,half=half); print('=====',lab)
    for mode,nm in (('carpan','puan × sabit düşüşü'),('ekle','%40+ düşeni kupona ekle')):
        b=run(mode,half=half)
        for c in sorted(a,key=lambda c:(c!='TÜMÜ',-a[c]['n'])):
            if half and c!='TÜMÜ': continue
            x,y=a[c],b[c]; print(f"  {nm[:22]:22s} {c:11s} {x['n']:3d} | şu an 6/6 {x['h6']:2d} net {x['pay']-x['cost']:>+10,.0f} | yeni ort {y['cost']/y['n']:4.0f} TL 6/6 {y['h6']:2d} net {y['pay']-y['cost']:>+10,.0f} | ek {sorted(set(y['W'])-set(x['W']))} kayıp {sorted(set(x['W'])-set(y['W']))}")
