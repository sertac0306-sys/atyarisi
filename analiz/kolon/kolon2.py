exec(open('/home/claude/kolon/kolon.py').read().split("WINS=collections")[0])
BUYUK={'istanbul','ankara','izmir','bursa','adana','kocaeli'}
WINS=collections.defaultdict(list); HIST=collections.defaultdict(list)
for i,r in enumerate(RACES):
    for h in r['h']:
        HIST[h['n']].append((r['d'],i))
        if h['pos']==1: WINS[h['n']].append((r['d'],r['c']))
def kolon2(name,day,back,last=4):
    out=[]
    past=[(d,i) for d,i in HIST.get(name,[]) if d<day and (day-d).days<=back][-last:]
    for d,i in past:
        r=RACES[i]; me=[h for h in r['h'] if h['n']==name]
        if not me or me[0]['pos'] is None: continue
        me=me[0]
        for h in r['h']:
            if h['n']==name or h['pos'] is None: continue
            later=[w for w in WINS.get(h['n'],[]) if d<w[0]<day]
            if not later: continue
            if me['pos']<h['pos']: on=True
            elif me['t'] and h['t'] and me['t']-h['t']<=0.6: on=False
            else: continue
            out.append(dict(fc=r['c'],rakip=h['n'],wc=[w[1] for w in later],on=on))
    return out
def ozet(K,today_city):
    rk={}
    for x in K: rk.setdefault(x['rakip'],x)
    V=list(rk.values())
    return dict(kol=len(V),
        kol_buyuk=sum(any(c in BUYUK for c in x['wc']) for x in V),
        kol_kucuk=sum(not any(c in BUYUK for c in x['wc']) for x in V),
        kol_formayni=sum(x['fc']==today_city for x in V),
        kol_formfarkli=sum(x['fc']!=today_city for x in V),
        kol_kazbugun=sum(today_city in x['wc'] for x in V),   # rakip sonra BUGÜNKÜ şehirde kazanmış
        kol_formbuyuk=sum(x['fc'] in BUYUK for x in V), kol_formkucuk=sum(x['fc'] not in BUYUK for x in V))
