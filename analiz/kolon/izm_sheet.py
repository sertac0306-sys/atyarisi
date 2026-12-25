exec(open('/home/claude/kolon/izmir.py').read().split("rows=[]")[0])
SH={}
for r in json.load(open('/tmp/claude-tool-results/9aaad6f2-f046-5768-820e-7921ea05243a/toolu_01Wuf6GDrRRczCg1WG1QQWoy-4ac8fea0.txt'))['values'][1:]:
    if len(r)>=6 and r[1]=='İzmir':
        try: SH.setdefault((dt.date.fromisoformat(r[0]),int(r[2])),{})[str(r[3]).strip()]=float(str(r[5]).replace(',','.'))
        except: pass
def kur(d,last,src,carp):
    ks=list(range(last-5,last+1)); out={'kosular':{}}; ap={}; lines=[]
    for k in ks:
        r=YR[(d,'izmir',k)]
        if src=='sheet':
            sp=SH.get((d,k),{}); ap[str(k)]={h['no']:dict(puan=sp.get(h['no'],0.5)) for h in r['h']}
        else:
            run=[dict(no=h['no'],name=h['name'],hp=fl(h['hp']),kg=h['kg'],jockey=h['jockey'],galop=GAL.get((d,'İzmir',k,csvparse.norm(h['name'].upper())))) for h in r['h']]
            pu=PU.race_puan(run,d,r['dist'],r['surf'],'izmir',r['breed'])
            ap[str(k)]={h['no']:dict(puan=round(min(200.0,PU.ham(pu[h['no']])),1) if pu.get(h['no']) else 0.5) for h in r['h']}
        out['kosular'][str(k)]={'atlar':[{'no':h['no']} for h in r['h']]}
        lines.append(f"R|{k}|{r['typ']}|{r['dist']}|{r['surf']}|{r['breed']}")
        for h in r['h']: lines.append(f"{h['name']}|{h['no']}|||||||{h['id']}")
    car=None
    if carp:
        pp=tempfile.NamedTemporaryFile('w',suffix='.txt',delete=False,encoding='utf-8'); pp.write('\n'.join(lines)); pp.close()
        car=K.izm_carpan(d.isoformat(),pp.name,'/home/claude/atyarisi/engine/races.pkl')
    res=K.build_su(out,ap,[str(k) for k in ks],{},carpan=car,budget=288)
    win={str(k):[h['no'] for h in YR[(d,'izmir',k)]['h'] if h['pos']==1] for k in ks}
    return sum(any(w in res['legs'][k] for w in win[k]) for k in win), res['komb']
R_=[]
for (d,c,last),py in sorted(PAY.items()):
    if c!='izmir' or d<dt.date(2026,10,15): continue
    if not all((d,'izmir',k) in YR for k in range(last-5,last+1)): continue
    if not all((d,k) in SH for k in range(last-5,last+1)): continue
    R_.append((d,last,py,kur(d,last,'sheet',False),kur(d,last,'sheet',True),kur(d,last,'app',False),kur(d,last,'app',True)))
print(len(R_),'İzmir altılısı (15.10–21.12, sheet puanı olan)')
for j,nm in ((3,'SHEET puanı, çarpansız (19.11 kurulumu)'),(4,'SHEET puanı + çarpanlar'),(5,'UYGULAMA puanı, çarpansız'),(6,'UYGULAMA puanı + çarpanlar (bugünkü)')):
    W=[(x[0].strftime('%d.%m'),round(x[2])) for x in R_ if x[j][0]==6]; cost=sum(x[j][1]*1.25 for x in R_)
    print(f"  {nm:42s} 5+/6 {sum(x[j][0]>=5 for x in R_):2d}  6/6 {len(W)}  ikramiye {sum(w for _,w in W):>8,}  maliyet {cost:>6,.0f}  net {sum(w for _,w in W)-cost:>+8,.0f}  {W}")
print('\nAltılı altılı (isabet sayıları):')
for d,last,py,a,b,c_,e in R_: print(f"  {d:%d.%m} koşu {last-5}-{last} ikramiye {py:>9,.0f}  sheet {a[0]}/6  sheet+ç {b[0]}/6  uyg {c_[0]}/6  uyg+ç {e[0]}/6")
