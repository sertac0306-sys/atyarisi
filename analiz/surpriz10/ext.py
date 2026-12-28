exec(open('/home/claude/surp/build.py').read())
D=pickle.load(open('ds2.pkl','rb'))
P=[r for r in pickle.load(open('/home/claude/seg/races.pkl','rb')) if r['tip']!='diger']
# jokey / antrenör formu (yalnız geçmiş): tarih sıralı kayıtlar
JK=collections.defaultdict(list); TR=collections.defaultdict(list)
for r in RACES:
    for h in r['h']:
        JK[h['jk']].append((r['d'],h['pos']==1)); TR[h['tr']].append((r['d'],h['pos']==1))
def rate(L,day,days):
    s=[w for d,w in L if day-dt.timedelta(days=days)<=d<day]; return (sum(s),len(s))
def cls(typ):
    m=re.search(r'Handikap\s*(\d+)',typ or ''); 
    if m: return ('H',int(m[1]))
    m=re.search(r'ŞARTLI\s*(\d+)|Şartlı\s*(\d+)',typ or '',re.I)
    if m: return ('Ş',int(m[1] or m[2]))
    return (None,None)
for x in D:
    r=IDX.get((x['d'],x['c'],P[x['race']]['k'])); me=next(h for h in r['h'] if h['n']==x['name'])
    w,n=rate(JK[me['jk']],x['d'],90); x['jokey90']=(w+1)/(n+10); x['jokey90_n']=n
    w,n=rate(TR[me['tr']],x['d'],45); x['antr45']=(w+1)/(n+10)
    past=[(d,rr,hh) for d,rr,hh in HIST[x['name']] if d<x['d']]
    hps=[h['hp'] for h in r['h'] if h['hp'] is not None]
    x['hp_maxa_fark']=(max(hps)-me['hp']) if hps and me['hp'] is not None else None
    kgs=[h['kg'] for h in r['h'] if h['kg']]; x['kg_ort_fark']=(me['kg']-np.mean(kgs)) if kgs and me['kg'] else None
    x['ilk_mesafe']=bool(past) and not any(abs(rr['dist']-r['dist'])<=100 for _,rr,_ in past)
    x['ilk_pist']=bool(past) and not any(rr['surf']==r['surf'] for _,rr,_ in past)
    x['antr_degisti']=bool(past) and past[-1][2]['tr']!=me['tr']
    c0=cls(r['typ']); x['sinif_dustu']=None
    if past:
        c1=cls(past[-1][1]['typ'])
        if c0[0] and c0[0]==c1[0]: x['sinif_dustu']=(c0[1]-c1[1])  # handikapta küçük sayı=üst grup? (Handikap 17 alt, 24 üst değil) -> işaret yönü test edilecek
    x['cins']='Dişi' if re.search(r'\s[dk]\s*$',(me['age'] or '').strip()+' ') or (me['age'] or '').strip()[-1:] in ('d','k') else 'Erkek'

pickle.dump(D,open('ds3.pkl','wb')); print('ok',len(D))
