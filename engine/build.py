import re,math,collections,pickle
from datetime import date
races=[]; cur=None
for line in open('yil.txt',encoding='utf-8'):
    line=line.rstrip('\n')
    if line.startswith('#'):
        d,c=line[1:].split('|'); day=date.fromisoformat(d); continue
    if line.startswith('R|'):
        _,k,ty,dist,surf,irk=line.split('|')
        cur={'date':day,'city':c,'k':int(k),'type':ty,'dist':int(dist) if dist else 0,'surf':surf,'irk':irk,'h':[]}; races.append(cur); continue
    f=line.split('|')
    if len(f)<13: continue
    nm,no,pos,age,kg,jok,trn,der,st,fark,gc,hp,hid=f
    def num(x):
        try:return float(x.replace(',','.'))
        except:return None
    kgv=num(kg.split('+')[0]) or 0
    if '+' in kg: kgv+=num(kg.split('+')[1]) or 0
    t=None
    m=re.match(r'(\d+)\.(\d+)\.(\d+)',der)
    if m: t=int(m.group(1))*60+int(m.group(2))+int(m.group(3))/100
    else:
        m=re.match(r'(\d+)\.(\d+)$',der)
        if m: t=int(m.group(1))+int(m.group(2))/100
    cur['h'].append(dict(nm=nm,no=no,pos=int(pos) if pos.isdigit() else None,age=age,kg=kgv,jok=jok,trn=trn,t=t,st=num(st),gc=gc,hp=num(hp),id=hid or nm))
races=[r for r in races if len(r['h'])>=3 and any(h['pos']==1 for h in r['h'])]
print('koşu',len(races),'at-koşu',sum(len(r['h']) for r in races))
print(collections.Counter(r['city'] for r in races))
pickle.dump(races,open('races.pkl','wb'))
