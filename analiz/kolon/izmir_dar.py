exec(open('/home/claude/kolon/izm_sheet.py').read().split("R_=[]")[0])
def kur2(d,last,back):
    ks=list(range(last-5,last+1)); out={'kosular':{}}; ap={}
    for k in ks:
        r=YR[(d,'izmir',k)]; sp=SH.get((d,k),{}); ap[str(k)]={h['no']:dict(puan=sp.get(h['no'],0.5)) for h in r['h']}
        out['kosular'][str(k)]={'atlar':[{'no':h['no']} for h in r['h']]}
    res=K.build_su(out,ap,[str(k) for k in ks],{},carpan=None,budget=288); legs={k:set(v) for k,v in res['legs'].items()}
    base={k:set(v) for k,v in legs.items()}
    if back:
        for k in ks:
            if len(legs[str(k)])>3: continue
            r=YR[(d,'izmir',k)]; o=sorted(ap[str(k)],key=lambda n:-ap[str(k)][n]['puan'])
            for h in r['h']:
                if h['no'] in legs[str(k)] or o.index(h['no'])>=4: continue
                if ozet(kolon2(csvparse.norm(h['name'].upper()),d,back),'izmir')['kol']>0: legs[str(k)].add(h['no'])
    win={str(k):[h['no'] for h in YR[(d,'izmir',k)]['h'] if h['pos']==1] for k in ks}
    return sum(any(w in legs[k] for w in win[k]) for k in win), math.prod(len(v) for v in legs.values())
L=[]
for (d,c,last),py in sorted(PAY.items()):
    if c!='izmir' or d<dt.date(2026,10,15): continue
    if not all((d,'izmir',k) in YR and (d,k) in SH for k in range(last-5,last+1)): continue
    L.append((d,last,py,kur2(d,last,None),kur2(d,last,30),kur2(d,last,120)))
for j,nm in ((3,'İzmir modeli (sheet puanı, 360 TL)'),(4,'+ dar kural, kolon 30 gün'),(5,'+ dar kural, kolon 120 gün')):
    W=[(x[0].strftime('%d.%m'),round(x[2])) for x in L if x[j][0]==6]; cost=sum(x[j][1]*1.25 for x in L)
    print(f"{nm:38s} {len(L)} altılı ort. {cost/len(L):5.0f} TL 5+/6 {sum(x[j][0]>=5 for x in L)} 6/6 {len(W)} ikramiye {sum(w for _,w in W):,} net {sum(w for _,w in W)-cost:+,.0f} {W}")
