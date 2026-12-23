import os, re, sys, math, pickle, datetime as dt, collections, numpy as np
sys.path.insert(0,'/home/claude/atyarisi'); from app.tjk import csvparse
from app import puan as PU
races=[]
for fn in sorted(os.listdir('csv')):
    day,c=fn[:-4].split('_'); d=dt.date.fromisoformat(day)
    try: cd=csvparse.parse(open('csv/'+fn,encoding='utf-8',errors='replace').read(),'results')
    except Exception: continue
    for rc in cd.races:
        rs=[a for a in rc.runners if a.pos and a.ganyan]
        if len(rs)<5 or sum(a.pos==1 for a in rs)!=1: continue
        races.append(dict(d=d,c=c,k=rc.no,type=rc.type or '',dist=rc.dist or 0,surf=rc.surface or '',breed=rc.breed or '',rs=rs))
races.sort(key=lambda r:(r['d'],r['c'],r['k']))
def t2s(t):
    m=re.match(r'(\d+)[:.](\d\d)[.,](\d\d)',t or '')
    return int(m[1])*60+int(m[2])+int(m[3])/100 if m else None
def kgf(s):
    try: return float((s or '').split('+')[0].replace(',','.'))
    except: return None
def sinif(t):
    t=t.upper()
    for fam in ('HANDIKAP','HANDİKAP','ŞARTLI','KV-','G ','MAIDEN'):
        pass
    m=re.search(r'(HANDİKAP|HANDIKAP|ŞARTLI|KV)[ -]*(\d+)',t)
    return (m[1].replace('I','İ') if m[1].startswith('HAND') else m[1], int(m[2])) if m else (('MAIDEN',0) if 'MAIDEN' in t else None)
# hız standardı
TT=collections.defaultdict(list)
for r in races:
    for a in r['rs']:
        s=t2s(a.time)
        if s: TT[(r['c'],r['dist'],r['surf'],r['breed'])].append(s)
TS={k:(np.mean(v),np.std(v)+1e-6) for k,v in TT.items() if len(v)>=15}
H=collections.defaultdict(list); J=collections.defaultdict(list); T=collections.defaultdict(list)
def rate(L,d,days):
    x=[w for dd,w in L if 0<(d-dd).days<=days]; return (sum(x)+0.5)/(len(x)+5)
X=[];meta=[]
NAMES=['yeni_taki','taki_cikti','kilo_dustu','jokey_yukseldi','aprantiden_jokeye','sinif_dustu','sinif_yukseldi','mesafe_degisti','pist_degisti','uzun_ara','hiz_iyi','yakin_bitirdi','ic_kulvar','antrenor_formda','hp_yuksek','bizim_puan']
for r in races:
    d=r['d']; rs=r['rs']; n=len(rs)
    g=np.array([a.ganyan for a in rs]); q=(1/g)/(1/g).sum()
    run=[dict(no=str(i),name=a.name,hp=a.hp,kg=kgf(a.kg),jockey=a.jockey) for i,a in enumerate(rs)]
    try: P=PU.race_puan(run,d,r['dist'],r['surf'],r['c']); pu=np.array([P[str(i)] for i in range(n)])
    except Exception: pu=np.ones(n)
    hps=np.array([float(a.hp) if (a.hp or '').isdigit() else np.nan for a in rs])
    F=[]
    for i,a in enumerate(rs):
        h=H[a.name]; last=h[-1] if h else None
        f=dict.fromkeys(NAMES,0.0)
        if last:
            f['yeni_taki']=float(bool(set(a.taki)-set(last['taki'])))
            f['taki_cikti']=float(bool(set(last['taki'])-set(a.taki)))
            k0,k1=kgf(last['kg']),kgf(a.kg); f['kilo_dustu']=max(0,(k0-k1)) if k0 and k1 else 0
            f['jokey_yukseldi']=rate(J[a.jockey.split(' AP')[0]],d,90)-rate(J[last['jok'].split(' AP')[0]],d,90)
            f['aprantiden_jokeye']=float(' AP' in last['jok'] and ' AP' not in a.jockey)
            s0,s1=sinif(last['type']),sinif(r['type'])
            if s0 and s1 and s0[0]==s1[0]: f['sinif_dustu']=float(s0[1]>s1[1]); f['sinif_yukseldi']=float(s0[1]<s1[1])
            f['mesafe_degisti']=float(abs(last['dist']-r['dist'])>=300); f['pist_degisti']=float(last['surf']!=r['surf'])
            f['uzun_ara']=float((d-last['d']).days>=45)
            zs=[x['z'] for x in h[-3:] if x['z'] is not None]; f['hiz_iyi']=max(zs) if zs else 0
            f['yakin_bitirdi']=float(2<=last['pos']<=4 and last['beh']<=1.5)
        st=int(a.start) if (a.start or '').isdigit() else None
        f['ic_kulvar']=float(st is not None and st<=3 and r['dist']<=1400)
        f['antrenor_formda']=rate(T[a.trainer],d,45)
        f['hp_yuksek']=0 if np.isnan(hps[i]) else (hps[i]-np.nanmean(hps))/(np.nanstd(hps)+1)
        f['bizim_puan']=math.log(pu[i])
        F.append([f[k] for k in NAMES])
    F=np.array(F); F[:,10]=F[:,10]-F[:,10].mean(); F[:,14]=F[:,14]; F[:,15]=F[:,15]-F[:,15].mean(); F[:,3]-=F[:,3].mean(); F[:,11-0]=F[:,11]; F[:,13]-=F[:,13].mean()
    y=[a.pos for a in rs].index(1)
    if d>=dt.date(2026,7,1): X.append((np.log(q),F,y,g,(d,r['c'],r['k']),[csvparse.norm(a.name) for a in rs]))
    # geçmişi güncelle
    def boy(x):
        x=(x or '').strip()
        for k,v in (('Burun',.05),('Kısa Baş',.1),('Baş',.2),('Boyun',.3),('Uzak',10)):
            if x.startswith(k): return v
        m=re.match(r'([\d,]+)',x); return float(m[1].replace(',','.')) if m else 3.0
    rso=sorted(rs,key=lambda a:a.pos); beh={}; acc=0
    for a in rso: beh[a.name]=acc; acc+=boy(a.fark)
    for a in rs:
        s=t2s(a.time); st_=TS.get((r['c'],r['dist'],r['surf'],r['breed'])); z=(st_[0]-s)/st_[1] if s and st_ else None
        H[a.name].append(dict(d=d,taki=a.taki,kg=a.kg,jok=a.jockey,type=r['type'],dist=r['dist'],surf=r['surf'],pos=a.pos,beh=beh[a.name],z=z))
        J[a.jockey.split(' AP')[0]].append((d,a.pos==1)); T[a.trainer].append((d,a.pos==1))
pickle.dump((X,NAMES),open('surpriz.pkl','wb'))
print('koşu',len(X))
