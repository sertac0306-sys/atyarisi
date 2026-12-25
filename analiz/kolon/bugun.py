exec(open('/home/claude/kolon/kolon.py').read())
import sqlite3
c=sqlite3.connect('/home/claude/atyarisi/data/atyarisi.db'); day=dt.date(2026,12,25)
SL={'izmir':'İzmir','istanbul':'İstanbul','ankara':'Ankara','bursa':'Bursa','adana':'Adana','antalya':'Antalya','kocaeli':'Kocaeli','sanliurfa':'Şanlıurfa','elazig':'Elazığ','diyarbakir':'Diyarbakır'}
cps=c.execute("select legs from coupon where date='2026-12-25' and city='izmir' and active=1").fetchall()
import json; legs=json.loads(cps[0][0]) if cps else {}
for rn,tm,typ in c.execute("select no,time,type from race where date='2026-12-25' and city='izmir' order by no"):
    H=c.execute("select u.no,u.name,u.puan,u.scratched from runner u join race r on u.race_id=r.id where r.date='2026-12-25' and r.city='izmir' and r.no=? order by u.puan desc",(rn,)).fetchall()
    print(f"\n{rn}. koşu {tm} {typ} | kupon: {legs.get(str(rn))}")
    for i,(no,nm,pu,scr) in enumerate(H):
        if scr: continue
        K=kolon(csvparse.norm(nm.strip().upper()),day)
        u={}
        for x in K: u.setdefault(x['rakip'],x)
        s='; '.join(f"{x['rakip'].title()} ({x['d']:%d.%m} {SL.get(x['c'],x['c'])}: bizimki {x['mypos']}., o {x['rpos']}. — {x['rel']}; {x['sonra']:%d.%m}'de kazandı)" for x in list(u.values())[:3])
        print(f"  {no:>2} {nm[:18]:18s} puan {pu:5.0f} sıra {i+1}  kolon {len(u)}  {s}")
