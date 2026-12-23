import os, sys, re, json, pickle, datetime as dt, numpy as np
sys.path.insert(0,'/home/claude/atyarisi')
from app import puan
from app.tjk import csvparse
V=json.load(open('/tmp/claude-tool-results/9aaad6f2-f046-5768-820e-7921ea05243a/toolu_01Y53q6yPnz8VSmbhJbuV6A3-41307bff.txt'))['values'][1:]
SLG={'Adana':'adana','İzmir':'izmir','İstanbul':'istanbul','Bursa':'bursa','Ankara':'ankara','Şanlıurfa':'sanliurfa','Elazığ':'elazig','Diyarbakır':'diyarbakir','Kocaeli':'kocaeli','Antalya':'antalya'}
GAL={};OLD={}
def fl(x):
    try: return float(str(x).replace('%','').replace(',','.'))
    except: return None
for r in V:
    r=r+['']*11
    try: key=(dt.date.fromisoformat(r[0]),SLG.get(r[1]),int(r[2]),csvparse.norm(r[4].strip().upper()))
    except Exception: continue
    GAL[key]=fl(r[8]); OLD[key]=fl(r[6])
def tip(t):
    T=t.upper().replace('İ','I')
    if 'MAIDEN' in T: return 'maiden'
    if 'SATIS' in T or 'SATIŞ' in T: return 'satis'
    if re.search(r'\bKV\b|KV-|\bG ?[123]\b|GRUP|ULS',T): return 'kv_grup'
    m=re.search(r'HANDIKAP\s*(\d+)',T)
    if m: return 'handikap_ust' if int(m[1])>=17 else 'handikap_alt'
    if 'ŞARTLI' in t.upper() or 'SARTLI' in T: return 'sartli'
    if 'HANDIKAP' in T: return 'handikap_alt'
    return 'diger'
out=[]
for fn in sorted(os.listdir('/home/claude/fit/csv')):
    day,c=fn[:-4].split('_'); d=dt.date.fromisoformat(day)
    if d<dt.date(2026,7,1): continue
    try: cd=csvparse.parse(open('/home/claude/fit/csv/'+fn,encoding='utf-8',errors='replace').read(),'results')
    except Exception: continue
    for rc in cd.races:
        rs=[a for a in rc.runners if a.pos and a.ganyan]
        if len(rs)<4 or sum(a.pos==1 for a in rs)!=1: continue
        nms=[csvparse.norm(csvparse.split_name(a.name)[0]) for a in rs]
        run=[dict(no=str(i),name=csvparse.split_name(a.name)[0],hp=a.hp,kg=a.kg,jockey=a.jockey,galop=GAL.get((d,c,rc.no,nms[i]))) for i,a in enumerate(rs)]
        F=puan.features(run,d,rc.dist or 0,rc.surface or '')
        X=np.array([[F[str(i)][k] for k in puan._model2()['K']] for i in range(len(rs))])
        old=[OLD.get((d,c,rc.no,n)) for n in nms]
        out.append(dict(d=d,c=c,k=rc.no,surf=rc.surface or '?',breed=rc.breed or '?',tip=tip(rc.type or ''),typ=rc.type,dist=rc.dist or 0,
                        X=X,y=[a.pos for a in rs].index(1),g=np.array([a.ganyan for a in rs]),old=old,galop=any(r['galop'] is not None for r in run)))
pickle.dump(out,open('races.pkl','wb'))
import collections
print(len(out),'galoplu',sum(r['galop'] for r in out),'eski şansı olan',sum(all(o is not None for o in r['old']) for r in out))
print(collections.Counter(r['tip'] for r in out)); print(collections.Counter(r['surf'] for r in out)); print(collections.Counter(r['breed'] for r in out))
