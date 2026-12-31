import sys,json,glob,collections,datetime as dt,pickle,math
sys.path.insert(0,'/home/claude/atyarisi')
from app import puan
from app.stil import _n
BK={}
for f in glob.glob('/home/claude/atyarisi/data/bankocu/gecmis/*.json'):
    d=f.split('/')[-1][:10]
    for key,v in json.load(open(f)).items():
        c,k=key.split('|'); BK[(d,c,int(k))]=v
YR={};cur=R=None
for ln in open('/home/claude/atyarisi/engine/yil.txt',encoding='utf-8'):
    ln=ln.rstrip('\n')
    if ln.startswith('#'): d,c=ln[1:].split('|'); cur=(d,c); continue
    if ln.startswith('R|'):
        f=ln.split('|'); R=(cur[0],cur[1],int(f[1])); YR[R]=dict(type=f[2],dist=int(f[3] or 0),surf=f[4],breed=f[5] if len(f)>5 else '',h=[]); continue
    p=ln.split('|')
    if len(p)>=13 and R in YR:
        try: pos=int(p[2])
        except: pos=None
        YR[R]['h'].append(dict(name=p[0],no=p[1],pos=pos,kg=p[4].split()[0].replace(',','.') if p[4] else None,jockey=p[5],hp=p[11] or None))
rows=[]
for key,v in BK.items():
    r=YR.get(key)
    if not r or not any(h['pos']==1 for h in r['h']): continue
    d=dt.date.fromisoformat(key[0])
    run=[dict(no=h['no'],name=h['name'],hp=h['hp'],kg=h['kg'],jockey=h['jockey'],galop=None) for h in r['h']]
    br='A' if r['breed'].upper().startswith('A') else 'I'
    pu=puan.race_puan(run,d,r['dist'],r['surf'],key[1],br)
    w={n:max(puan.ham(x),1)**1.3 for n,x in pu.items()}; tw=sum(w.values())
    bm={_n(a['ad']):(int(n),a) for n,a in v['atlar'].items()}
    for h in r['h']:
        m=bm.get(_n(h['name']))
        if not m: continue
        rows.append(dict(d=d,c=key[1],k=key[2],name=h['name'],win=h['pos']==1,p3=w[h['no']]/tw,rk=1+sum(1 for x in w.values() if x>w[h['no']]),
            typ=r['type'],dist=r['dist'],surf=r['surf'],breed=br,bk=m[1],bkno=m[0],tempo=v['tempo'],gruplar=v['gruplar'],
            bk_on=m[0] in (v['gruplar'].get('Öne gidecekler') or []),ganyan=None))
pickle.dump(rows,open('/home/claude/bk/ds.pkl','wb'))
print(len(rows),'at',len({(r['d'],r['c'],r['k']) for r in rows}),'koşu',collections.Counter(r['d'].month for r in rows))
