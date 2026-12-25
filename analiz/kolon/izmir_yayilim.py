exec(open('/home/claude/kolon/izm_sheet.py').read().split("R_=[]")[0])
APP={}
def kur2(d,last,g):
    ks=list(range(last-5,last+1)); out={'kosular':{}}; ap={}
    for k in ks:
        r=YR[(d,'izmir',k)]
        if (d,k) not in APP:
            run=[dict(no=h['no'],name=h['name'],hp=fl(h['hp']),kg=h['kg'],jockey=h['jockey'],galop=GAL.get((d,'İzmir',k,csvparse.norm(h['name'].upper())))) for h in r['h']]
            pu=PU.race_puan(run,d,r['dist'],r['surf'],'izmir',r['breed']); APP[(d,k)]={n:PU.ham(v) for n,v in pu.items()}
        ap[str(k)]={h['no']:dict(puan=max(APP[(d,k)].get(h['no'],0.5),0.5)**g) for h in r['h']}
        out['kosular'][str(k)]={'atlar':[{'no':h['no']} for h in r['h']]}
    res=K._build_su_211(out,ap,[str(k) for k in ks],{},budget=288)
    win={str(k):[h['no'] for h in YR[(d,'izmir',k)]['h'] if h['pos']==1] for k in ks}
    return sum(any(w in res['legs'][k] for w in win[k]) for k in win)
L=[(d,last,py) for (d,c,last),py in sorted(PAY.items()) if c=='izmir' and d>=dt.date(2026,8,1) and all((d,'izmir',k) in YR for k in range(last-5,last+1))]
for g in (1.0,0.7,0.5,0.35,0.25):
    H=[(d,last,py,kur2(d,last,g)) for d,last,py in L]
    W=[(d.strftime('%d.%m'),round(py)) for d,last,py,h in H if h==6]
    print(f"uygulama puanı^{g}: {len(H)} altılı, 5+/6 {sum(h>=5 for *_,h in H)}, 6/6 {len(W)}, ikramiye {sum(w for _,w in W):,}  {W}")
