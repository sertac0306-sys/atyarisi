exec(open('/home/claude/kolon/izmir.py').read().split("rows=[]")[0])
d=dt.date(2026,11,19); last=7; ks=list(range(2,8)); out={'kosular':{}}; ap={}
for k in ks:
    r=YR[(d,'izmir',k)]
    run=[dict(no=h['no'],name=h['name'],hp=fl(h['hp']),kg=h['kg'],jockey=h['jockey'],galop=GAL.get((d,'İzmir',k,csvparse.norm(h['name'].upper())))) for h in r['h']]
    pu=PU.race_puan(run,d,r['dist'],r['surf'],'izmir',r['breed'])
    ap[str(k)]={h['no']:dict(puan=round(min(200.0,PU.ham(pu[h['no']])),1)) for h in r['h']}
    out['kosular'][str(k)]={'atlar':[{'no':h['no']} for h in r['h']]}
    w=[h for h in r['h'] if h['pos']==1][0]
    o=sorted(ap[str(k)],key=lambda n:-ap[str(k)][n]['puan'])
    print(k,'kazanan',w['no'],w['name'],'puan',ap[str(k)][w['no']]['puan'],'sıra',o.index(w['no'])+1,'galop var' if any(x['galop'] for x in run) else 'galop yok')
r=K._build_su_211(out,ap,[str(k) for k in ks],{},budget=288); print('çarpansız',{k:v for k,v in r['legs'].items()})
