import sys,os,re,json,math,pickle,collections,datetime as dt,tempfile
sys.path.insert(0,'/home/claude/atyarisi'); sys.path.insert(0,'/home/claude/atyarisi/engine')
os.chdir('/home/claude/seg')
exec(open('/home/claude/seg/kupon.py').read().split("for nm in")[0].split("def opt")[0])
from app import puan as PU
from app.tjk import csvparse
import kupon_kur as K
exec(open('/home/claude/kolon/kolon2.py').read())   # RACES (yil.txt), kolon2, ozet
V=json.load(open('/tmp/claude-tool-results/9aaad6f2-f046-5768-820e-7921ea05243a/toolu_01Y53q6yPnz8VSmbhJbuV6A3-41307bff.txt'))['values'][1:]
GAL={}
for r in V:
    r=r+['']*11
    try: GAL[(dt.date.fromisoformat(r[0]),r[1],int(r[2]),csvparse.norm(r[4].strip().upper()))]=float(str(r[8]).replace(',','.'))
    except Exception: pass
# yil.txt koşuları: tam satırlar
YR={}; cur=None; Rr=None
for ln in open('/home/claude/atyarisi/engine/yil.txt',encoding='utf-8'):
    ln=ln.rstrip('\n')
    if ln.startswith('#'): d,c=ln[1:].split('|'); cur=(dt.date.fromisoformat(d),c); continue
    if ln.startswith('R|'):
        f=ln.split('|'); Rr=dict(k=int(f[1]),typ=f[2],dist=int(f[3] or 0),surf=f[4],breed=f[5],h=[]); YR[(cur[0],cur[1],Rr['k'])]=Rr; continue
    p=ln.split('|')
    if len(p)<13 or Rr is None: continue
    Rr['h'].append(dict(name=p[0].strip(),no=p[1].strip(),pos=int(p[2]) if p[2].isdigit() else None,kg=p[4],jockey=p[5],hp=p[11],id=p[12]))
def fl(x):
    try: return float(str(x).replace(',','.').split('+')[0])
    except: return None
def altili(d,last,kolmode=None,kback=30):
    ks=list(range(last-5,last+1)); out={'kosular':{}}; ap={}; lines=[]
    for k in ks:
        r=YR[(d,'izmir',k)]
        run=[dict(no=h['no'],name=h['name'],hp=fl(h['hp']),kg=h['kg'],jockey=h['jockey'],galop=GAL.get((d,'İzmir',k,csvparse.norm(h['name'].upper())))) for h in r['h']]
        pu=PU.race_puan(run,d,r['dist'],r['surf'],'izmir',r['breed'])
        ap[str(k)]={h['no']:dict(puan=round(min(200.0,PU.ham(pu[h['no']])),1) if pu.get(h['no']) else 0.5) for h in r['h']}
        out['kosular'][str(k)]={'atlar':[{'no':h['no']} for h in r['h']]}
        lines.append(f"R|{k}|{r['typ']}|{r['dist']}|{r['surf']}|{r['breed']}")
        for h in r['h']: lines.append(f"{h['name']}|{h['no']}|||||||{h['id']}")
    pp=tempfile.NamedTemporaryFile('w',suffix='.txt',delete=False,encoding='utf-8'); pp.write('\n'.join(lines)); pp.close()
    car=K.izm_carpan(d.isoformat(),pp.name,'/home/claude/atyarisi/engine/races.pkl')
    res=K.build_su(out,ap,[str(k) for k in ks],{},carpan=car,budget=288)
    legs={k:set(v) for k,v in res['legs'].items()}
    if kolmode:
        for k in ks:
            r=YR[(d,'izmir',k)]; best=None
            for h in r['h']:
                if h['no'] in legs[str(k)]: continue
                z=ozet(kolon2(csvparse.norm(h['name'].upper()),d,kback),'izmir')
                if (z['kol_formbuyuk'] if True else z['kol'])>0:
                    sc=res['info'][str(k)]['P'].get(h['no'],0)
                    if best is None or sc>best[0]: best=(sc,h['no'],k)
            if best and kolmode=='her': legs[str(k)].add(best[1])
            if best and kolmode=='tek': altili.cand=getattr(altili,'cand',[])+[best]
        if kolmode=='tek' and getattr(altili,'cand',None):
            b=max(altili.cand); legs[str(b[2])].add(b[1]); altili.cand=[]
    win={str(k):[h['no'] for h in YR[(d,'izmir',k)]['h'] if h['pos']==1] for k in ks}
    hits=sum(any(w in legs[k] for w in win[k]) for k in win)
    return hits, math.prod(len(v) for v in legs.values()), legs, win
rows=[]
for (d,c,last),py in sorted(PAY.items()):
    if c!='izmir' or d<dt.date(2026,8,1): continue
    if not all((d,'izmir',k) in YR for k in range(last-5,last+1)): continue
    r0=altili(d,last); r1=altili(d,last,'her'); r2=altili(d,last,'tek')
    rows.append((d,last,py,r0,r1,r2))
pickle.dump(rows,open('/home/claude/kolon/izmir_rows.pkl','wb'))
def ozetle(lab,since):
    S=[x for x in rows if x[0]>=since]
    print(f"\n==== {lab}: {len(S)} İzmir altılısı ====")
    for j,nm in ((3,'İzmir modeli (360 TL, 208 bin sistemi)'),(4,'+ her ayağa 1 kolonlu at'),(5,'+ altılıya sadece 1 kolonlu at')):
        cost=sum(x[j][1]*1.25 for x in S); W=[round(x[2]) for x in S if x[j][0]==6]; h5=sum(x[j][0]>=5 for x in S)
        print(f"  {nm:42s} ort. {cost/len(S):5.0f} TL  5+/6 {h5:3d}  6/6 {len(W):2d}  ikramiye {sum(W):>9,}  maliyet {cost:>8,.0f}  net {sum(W)-cost:>+9,.0f}  {sorted(W)}")
ozetle('Ağustos–21 Aralık',dt.date(2026,8,1)); ozetle('Kupon yapmaya başladığımız 12 Ekim–21 Aralık',dt.date(2026,10,12))
for d,last,py,r0,r1,r2 in rows:
    if d==dt.date(2026,11,19): print('\n19.11 kontrol: İzmir modeli',r0[0],'/6',r0[1],'komb, legs',{k:sorted(v) for k,v in r0[2].items()},'kazananlar',r0[3])
