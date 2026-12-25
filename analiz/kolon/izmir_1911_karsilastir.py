exec(open('/home/claude/kolon/izm_sheet.py').read().split("R_=[]")[0])
d=dt.date(2026,11,19)
for k in range(2,8):
    r=YR[(d,'izmir',k)]
    run=[dict(no=h['no'],name=h['name'],hp=fl(h['hp']),kg=h['kg'],jockey=h['jockey'],galop=GAL.get((d,'İzmir',k,csvparse.norm(h['name'].upper())))) for h in r['h']]
    pu=PU.race_puan(run,d,r['dist'],r['surf'],'izmir',r['breed']); F=PU.features(run,d,r['dist'],r['surf'])
    sp=SH[(d,k)]
    rows=sorted(r['h'],key=lambda h:-(sp.get(h['no']) or 0))[:6]
    print(f"\n{k}. koşu {r['typ']} {r['dist']} {r['surf']}")
    for h in rows:
        f=F[h['no']]
        print(f"  {h['no']:>2} {h['name'][:16]:16s} bitiş {h['pos']}  sheet {sp.get(h['no'])}  uyg {min(200,PU.ham(pu[h['no']])):5.0f}  hp {h['hp']:>3} form {f['form']:.2f} galop {run[[x['no'] for x in run].index(h['no'])]['galop']} hız {f.get('hiz',0):+.2f} ara {f['ara']:.0f}")
