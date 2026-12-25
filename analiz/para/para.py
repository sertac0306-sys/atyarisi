import sqlite3,collections,math,datetime as dt,numpy as np
c=sqlite3.connect('/home/claude/atyarisi/data/atyarisi.db')
races={}
for rid,d,city,no,tm,typ,dist,surf,breed in c.execute("select id,date,city,no,time,type,dist,surface,breed from race where finished=1"):
    races[(d,city,no)]=dict(id=rid,time=tm,typ=typ or '',dist=dist or 0,surf=surf or '',breed=breed or '',h={})
for rid,no,age,puan,p,pos,scr in c.execute("select race_id,no,age,puan,p,pos,scratched from runner"):
    for k,r in races.items():
        pass
RID={v['id']:k for k,v in races.items()}
for rid,no,age,puan,p,pos,scr in c.execute("select race_id,no,age,puan,p,pos,scratched from runner"):
    k=RID.get(rid)
    if k and not scr: races[k]['h'][no]=dict(age=age or '',puan=puan or 0,p=p,pos=pos)
S=collections.defaultdict(lambda: collections.defaultdict(list))
for t,d,city,rn,no,agf,ik in c.execute("select taken_at,date,city,race_no,no,agf,m_normal from agf_snapshot order by taken_at"):
    S[(d,city,rn)][no].append((dt.datetime.fromisoformat(t)+dt.timedelta(hours=3),agf,ik))
def fam(t):
    u=t.upper()
    for k,v in [('MAIDEN','Maiden'),('SATIŞ','Satış'),('HANDIKAP','Handikap'),('ŞARTLI','Şartlı'),('KV','KV')]:
        if k in u: return v
    return 'Grup/diğer'
rows=[]
for k,r in races.items():
    if k not in S or not any(h['pos']==1 for h in r['h'].values()): continue
    d=dt.date.fromisoformat(k[0]); hh,mm=map(int,r['time'].split('.')[:2]) if '.' in r['time'] else map(int,r['time'].split(':')[:2])
    start=dt.datetime.combine(d,dt.time(hh,mm))
    H=r['h']; nos=[n for n in H if n in S[k]]
    if len(nos)<4: continue
    def at(no,cut,col):
        L=[x for x in S[k][no] if x[0]<=cut and x[col] is not None]
        return L[-1][col] if L else None
    def first(no,col,after):
        L=[x for x in S[k][no] if x[0]>=after and x[0]<=start and x[col] is not None]
        return L[0][col] if L else None
    after=dt.datetime.combine(d,dt.time(10,0))   # sabah ince havuzu dışarıda bırak
    ag_end={n:at(n,start,1) for n in nos}; ag_0={n:first(n,1,after) for n in nos}
    ik_end={n:at(n,start,2) for n in nos}; ik_0={n:first(n,2,after) for n in nos}
    if any(v is None for v in ag_end.values()) or any(v is None for v in ag_0.values()): continue
    tot=sum(H[n]['puan'] for n in nos) or 1
    pz={n:max(H[n]['p'] or 0,1e-4) for n in nos}; sp=sum(pz.values()); pz={n:v/sp for n,v in pz.items()}
    rk={n:i+1 for i,n in enumerate(sorted(nos,key=lambda n:-H[n]['puan']))}
    sex='Dişi' if H[nos[0]]['age'].strip()[-1:] in ('d','k') else 'Erkek'
    for n in nos:
        rows.append(dict(race=k,city=k[1],surf=r['surf'],breed=r['breed'],typ=fam(r['typ']),dist='≤1200' if r['dist']<=1200 else ('1300-1800' if r['dist']<=1800 else '1900+'),
            sex='Dişi' if H[n]['age'].strip()[-1:] in ('d','k') else 'Erkek',no=n,win=H[n]['pos']==1,rk=rk[n],p=pz[n],
            agf=max(ag_end[n],0.1),dagf=ag_end[n]-ag_0[n],ik=ik_end[n],dik=(ik_end[n]-ik_0[n]) if ik_end[n] is not None and ik_0[n] is not None else None))
import pickle; pickle.dump(rows,open('rows.pkl','wb'))
R=collections.defaultdict(list)
for x in rows: R[x['race']].append(x)
print('koşu',len(R),'at',len(rows),'ikili verili koşu',sum(1 for L in R.values() if all(x['dik'] is not None for x in L)))
# 1) her koşuda en çok yükselen (AGF) ve (ikili)
for col,ad in (('dagf','AGF yükselişi'),('dik','Müşterek ikili yükselişi')):
    n=w=e=0;nb=wb=eb=0
    for L in R.values():
        if any(x[col] is None for x in L): continue
        top=max(L,key=lambda x:x[col]); n+=1; w+=top['win']; e+=top['agf']/sum(y['agf'] for y in L)
        if top[col]>=3: nb+=1; wb+=top['win']; eb+=top['agf']/sum(y['agf'] for y in L)
    print(f"{ad}: en çok yükselen at {n} koşuda {w} kazandı (%{100*w/max(n,1):.0f}), son AGF'ye göre beklenen %{100*e/max(n,1):.0f}; yükselişi 3+ puan olanlar {nb} koşu, {wb} kazandı, beklenen {eb:.1f}")
pickle.dump(R,open('R.pkl','wb'))
