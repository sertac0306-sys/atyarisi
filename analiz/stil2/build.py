import pickle,csv,collections,datetime as dt,numpy as np,sys
sys.path.insert(0,'/home/claude/atyarisi')
from app.tjk import csvparse
N=lambda s: csvparse.norm((s or '').strip().upper())
D=pickle.load(open('/home/claude/sehir/ds7.pkl','rb'))
# stil history
S=collections.defaultdict(list)
for r in csv.DictReader(open('/home/claude/atyarisi/data/stil_arsiv.csv',encoding='utf-8')):
    S[N(r['at'])].append((dt.date.fromisoformat(r['tarih']),r))
for v in S.values(): v.sort(key=lambda x:x[0])
def num(x):
    try: return int(str(x).replace('+',''))
    except: return None
# galop
GL=collections.defaultdict(list)
for r in csv.DictReader(open('/home/claude/atyarisi/data/galop_kg_arsiv.csv',encoding='utf-8')):
    GL[(r['tarih'],r['sehir'],N(r['at']))].append(r)
def fl(x):
    try: return float(x)
    except: return None
for x in D:
    h=[r for d0,r in S.get(N(x['name']),[]) if d0<x['d']][-3:]
    x['st_n']=len(h)
    x['st_on']=(sum(r['stil']=='Önde' for r in h)/len(h)) if h else None
    x['st_ger']=(sum(r['stil']=='Geride' for r in h)/len(h)) if h else None
    last=h[-1] if h else None
    s,b=(num(last['son']),num(last['bitis'])) if last else (None,None)
    x['diri']=(s-b) if (s is not None and b is not None) else None
    e=num(last['erken']) if last else None
    x['erken_last']=e
    g=GL.get((x['d'].isoformat(),x['c'],N(x['name'])),[])
    g=sorted(g,key=lambda r:r['g_tarih'],reverse=True)
    x['gal_n14']=sum(1 for r in g if (x['d']-dt.date.fromisoformat(r['g_tarih'])).days<=14)
    tr=None
    for key in ('s600','s400','s800'):
        vals=[(r['g_tarih'],fl(r[key]),r['pist']) for r in g if fl(r[key])]
        if len(vals)>=2 and vals[0][2]==vals[1][2]:
            tr=vals[1][1]-vals[0][1]  # pozitif = son galop daha hızlı
            if key=='s400': tr*=1.5
            if key=='s800': tr*=0.75
            break
    x['gal_trend']=tr
G=collections.defaultdict(list)
for x in D: G[x['race']].append(x)
for L in G.values():
    on=[x for x in L if x['st_on'] is not None and x['st_on']>=0.5]
    known=sum(x['st_on'] is not None for x in L)
    for x in L:
        x['n_on']=len(on); x['known']=known
        x['tek_kacak']=bool(x['st_on'] is not None and x['st_on']>=0.5 and len(on)==1)
        x['tempo']=None if known<len(L)*0.6 else ('yavas' if len(on)<=1 else ('hizli' if len(on)>=3 else 'orta'))
pickle.dump(D,open('/home/claude/stil/ds8.pkl','wb'))
L2=[x for x in D if x['d']>=dt.date(2026,10,20)]
print('ekim20+ at',len(L2),'stil geçmişi var',sum(x['st_n']>0 for x in L2),'galop trend var',sum(x['gal_trend'] is not None for x in L2), 'tempo belirli koşu',len({x['race'] for x in L2 if x['tempo']}))
