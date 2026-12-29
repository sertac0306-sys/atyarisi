exec(open('/home/claude/kolon/izm_sheet.py').read().split("R_=[]")[0])
D=pickle.load(open('/home/claude/surp/ds5.pkl','rb'))
Pp=[r for r in pickle.load(open('/home/claude/seg/races.pkl','rb')) if r['tip']!='diger']
DGN=collections.defaultdict(set)
for x in D:
    if x['c']!='izmir' or not (4.5<=x['ganyan']<12) or x['tip'] in ('handikap_ust','satis'): continue
    a=(x['rk']==1)+(x['kol_30']>0)+bool(x.get('buyukten_kucuge'))+(x['X_hiz']>=0.183)
    e=(x.get('hp_fark') is not None and x['hp_fark']>=2)+(x.get('ara') is not None and x['ara']>60)+bool(x['ilk_kosu'])
    if a-e>=2: DGN[(x['d'],Pp[x['race']]['k'])].add(x['name'])
def kur3(d,last,add):
    ks=list(range(last-5,last+1)); out={'kosular':{}}; ap={}
    for k in ks:
        r=YR[(d,'izmir',k)]; sp=SH.get((d,k),{}); ap[str(k)]={h['no']:dict(puan=sp.get(h['no'],0.5)) for h in r['h']}
        out['kosular'][str(k)]={'atlar':[{'no':h['no']} for h in r['h']]}
    res=K.build_su(out,ap,[str(k) for k in ks],{},carpan=None,budget=288); legs={k:set(v) for k,v in res['legs'].items()}
    if add:
        for k in ks:
            for h in YR[(d,'izmir',k)]['h']:
                if csvparse.norm(h['name'].upper()) in DGN.get((d,k),set()): legs[str(k)].add(h['no'])
    win={str(k):[h['no'] for h in YR[(d,'izmir',k)]['h'] if h['pos']==1] for k in ks}
    return sum(any(w in legs[k] for w in win[k]) for k in win), math.prod(len(v) for v in legs.values())
L=[]
for (d,c,last),py in sorted(PAY.items()):
    if c!='izmir' or d<dt.date(2026,10,15): continue
    if not all((d,'izmir',k) in YR and (d,k) in SH for k in range(last-5,last+1)): continue
    L.append((d,py,kur3(d,last,False),kur3(d,last,True)))
for j,nm in ((2,'İzmir modeli'),(3,'İzmir modeli + DEĞER')):
    W=[(x[0].strftime('%d.%m'),round(x[1])) for x in L if x[j][0]==6]; cost=sum(x[j][1]*1.25 for x in L)
    print(f"{nm:24s} {len(L)} altılı ort {cost/len(L):.0f} TL 6/6 {len(W)} ikramiye {sum(w for _,w in W):,} net {sum(w for _,w in W)-cost:+,.0f} {W}")
