import sys,re,pickle,datetime as dt,collections,time
sys.path.insert(0,'/home/claude/atyarisi')
from app.tjk.client import Tjk
from app.tjk.cities import BY_SLUG
A=pickle.load(open('/home/claude/bk/ds.pkl','rb'))
keys=sorted({(r['d'],r['c']) for r in A})
t=Tjk(); PAY={}
for d,c in keys:
    try: x=t.results_csv(d,BY_SLUG[c]) or ''
    except Exception as e: print('hata',d,c,e); continue
    for m in re.finditer(r"6'LI GANYAN\([^)]*\)\s*:\s*([\d.]+,\d\d) TL",x):
        hs=re.findall(r"^(\d+)\. Kosu",x[:m.start()],re.M)
        if hs: PAY[(d,c,int(hs[-1]))]=float(m[1].replace('.','').replace(',','.'))
    time.sleep(0.3)
pickle.dump(PAY,open('/home/claude/bk/pay.pkl','wb')); print(len(keys),'gün-şehir',len(PAY),'altılı ikramiyesi')
