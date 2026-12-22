import pickle,math,re,collections,numpy as np
from datetime import timedelta
races=pickle.load(open('races.pkl','rb')); races.sort(key=lambda r:(r['date'],r['city'],r['k']))
def cls(t):
    if t.startswith('Maiden'): return 0
    m=re.search(r'SATIŞ (\d+)|Satış (\d+)',t)
    if m or 'Satış' in t: return 1
    m=re.search(r'ŞARTLI (\d+)',t)
    if m:
        n=int(m.group(1)); return 3 if n>=19 else (2 if n<=2 else (3 if n<=4 else 4))
    m=re.search(r'Handikap (\d+)',t)
    if m:
        n=int(m.group(1)); return 3 if n<=14 else (4 if n<=16 else 5)
    if 'KV' in t or 'Kısa Vade' in t: return 5
    if re.search(r'G \d',t): return 6
    return 3
# hız standardı: şehir-pist-mesafe-ırk medyan süresi ve std (tüm veri; hafif sızıntı kabul)
S=collections.defaultdict(list)
for r in races:
    for h in r['h']:
        if h['t']: S[(r['city'],r['surf'],r['dist'],r['irk'])].append(h['t'])
ST={k:(np.median(v),max(np.std(v),0.5)) for k,v in S.items() if len(v)>=20}
hist=collections.defaultdict(list)   # horse -> list of dict(date,pos,n,fark,spd,cls,city,surf,dist)
jk=collections.defaultdict(list); tr=collections.defaultdict(list)  # (date,win)
def rate(L,day,days=90,prior=0.09,k=10):
    w=n=0
    for d,x in reversed(L):
        if (day-d).days>days: break
        if d>=day: continue
        n+=1; w+=x
    return (w+prior*k)/(n+k)
def flen(s):
    if not s: return 0
    s=s.lower()
    if 'burun' in s: return 0.05
    if 'kafa' in s: return 0.2
    if 'boyun' in s: return 0.3
    m=re.match(r'([\d,]+)?\s*(yarım)?',s); v=0
    try: v=float(m.group(1).replace(',','.')) if m.group(1) else 0
    except: v=0
    if 'yarım' in s: v+=0.5
    if 'uzak' in s: v=15
    return min(v,15)
FN=['log1p koşu','ilk koşu','ara log','ara 60+','son sıra%','son3 sıra%','kariyer kaz.','son fark boy','hız (son3 en iyi)','hız yok','HP z','kilo fark','kulvar/n','jokey 90g','antrenör 90g','aynı pist-mesafe ilk3','sınıf değişimi','yaş']
data=[]
for r in races:
    day=r['date']; n=len(r['h']); c=cls(r['type'])
    hps=[h['hp'] for h in r['h'] if h['hp']]; hm=np.mean(hps) if hps else 0; hs=np.std(hps) if len(hps)>1 and np.std(hps)>0 else 1
    kgs=np.mean([h['kg'] for h in r['h']])
    X=[];pos=[]
    for h in r['h']:
        H=[e for e in hist[h['id']] if e['date']<day]
        np_=len(H)
        last=H[-1] if H else None
        ara=(day-last['date']).days if last else 0
        sp=[e['spd'] for e in H[-3:] if e['spd'] is not None]
        same=[e for e in H if e['city']==r['city'] and e['surf']==r['surf'] and abs(e['dist']-r['dist'])<=100]
        top3=(sum(1 for e in same if e['pos'] and e['pos']<=3)+0.3*2)/(len(same)+2)
        wins=sum(1 for e in H if e['pos']==1)
        ag=re.match(r'(\d+)',h['age']); ag=int(ag.group(1)) if ag else 4
        X.append([math.log1p(np_), np_==0, math.log1p(ara)/5 if last else 0, ara>=60,
                  (last['pos']/last['n']) if last and last['pos'] else 0.5,
                  np.mean([e['pos']/e['n'] for e in H[-3:] if e['pos']]) if H and any(e['pos'] for e in H[-3:]) else 0.5,
                  (wins+0.1)/(np_+1), (last['fark'] if last else 5)/5,
                  max(sp) if sp else 0, not sp, ((h['hp']-hm)/hs) if h['hp'] else 0, (h['kg']-kgs)/2,
                  (h['st'] or n/2)/n, rate(jk[h['jok']],day), rate(tr[h['trn']],day), top3,
                  (c-last['cls']) if last else 0, (ag-4)/2])
        pos.append(h['pos'])
    if any(p==1 for p in pos):
        data.append(dict(date=day,city=r['city'],k=r['k'],X=np.array(X,dtype=float),y=pos.index(1),nos=[h['no'] for h in r['h']],names=[h['nm'] for h in r['h']],pos=pos,n=n))
    # güncelle
    for h in r['h']:
        sd=ST.get((r['city'],r['surf'],r['dist'],r['irk']))
        spd=(-(h['t']-sd[0])/sd[1]) if (sd and h['t']) else None
        hist[h['id']].append(dict(date=day,pos=h['pos'],n=n,fark=flen(h['gc'] if False else ''),spd=spd,cls=c,city=r['city'],surf=r['surf'],dist=r['dist']))
        jk[h['jok']].append((day,h['pos']==1)); tr[h['trn']].append((day,h['pos']==1))
pickle.dump((data,FN),open('data.pkl','wb')); print(len(data))
