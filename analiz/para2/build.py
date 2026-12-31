import sys; sys.path.insert(0,'/home/claude/atyarisi')
import datetime as dt, collections, pickle
from app.db import SessionLocal, AgfSnapshot, Race, Coupon
from app.jobs import race_dt
from sqlalchemy import select
OUT=[]
with SessionLocal() as s:
    snaps=collections.defaultdict(list)
    for a in s.scalars(select(AgfSnapshot).where(AgfSnapshot.date>=dt.date(2026,12,24))):
        snaps[(a.date,a.city,a.race_no)].append(a)
    for r in s.scalars(select(Race).where(Race.date>=dt.date(2026,12,24))):
        H=[h for h in r.runners if not h.scratched]
        if not any(h.pos==1 for h in H): continue
        S=snaps.get((r.date,r.city,r.no),[])
        if not S: continue
        try: t0=race_dt(r.date,r.time).replace(tzinfo=None)-dt.timedelta(hours=3)
        except Exception: t0=None
        S=[a for a in S if t0 is None or a.taken_at<=t0]
        if not S: continue
        ts=sorted({a.taken_at for a in S}); first,last=ts[0],ts[-1]
        def at(t,no,key):
            for a in S:
                if a.taken_at==t and a.no==no: return getattr(a,key)
        rows=[]
        for h in H:
            # first time a value exists
            def firstv(key):
                for t in ts:
                    v=at(t,h.no,key)
                    if v is not None: return v
            def lastv(key):
                for t in reversed(ts):
                    v=at(t,h.no,key)
                    if v is not None: return v
            rows.append(dict(no=h.no,name=h.name,win=h.pos==1,pos=h.pos,p=h.p or 0,puan=h.puan or 0,ganyan=h.ganyan,
                             agf0=firstv('agf'),agf1=lastv('agf'),m0=firstv('m_normal'),m1=lastv('m_normal'),c0=firstv('m_cifte'),c1=lastv('m_cifte'),
                             kg=h.kg,age=getattr(h,'age',None),ekuri=getattr(h,'ekuri',None)))
        OUT.append(dict(date=r.date,city=r.city,no=r.no,type=r.type,dist=r.dist,surface=r.surface,breed=getattr(r,'breed',''),hours=(last-first).total_seconds()/3600,nsnap=len(ts),H=rows))
    G=[dict(date=c.date,city=c.city,bet=c.bet,legs=c.legs,detail=c.detail,status=c.status,hits=c.hits,payout=c.payout_tl,cost=c.cost_tl,lr=c.leg_results) for c in s.scalars(select(Coupon).where(Coupon.active.is_(True),Coupon.date>=dt.date(2026,12,22)))]
pickle.dump((OUT,G),open('/home/claude/para2/ds.pkl','wb'))
print(len(OUT),'koşu', collections.Counter(o['city'] for o in OUT), 'm var',sum(all(h['m1'] is not None for h in o['H']) for o in OUT))
print('ort saat',sum(o['hours'] for o in OUT)/len(OUT))
