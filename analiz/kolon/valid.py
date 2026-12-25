exec(open('/home/claude/kolon/kolon.py').read())
P=[r for r in pickle.load(open('/home/claude/seg/races.pkl','rb')) if r['tip']!='diger']; OOF,_=pickle.load(open('/home/claude/seg/oof.pkl','rb'))
NM={}
for fn in sorted(os.listdir('/home/claude/fit/csv')):
    day,c=fn[:-4].split('_'); d=dt.date.fromisoformat(day)
    if d<dt.date(2026,7,1): continue
    try: cd=csvparse.parse(open('/home/claude/fit/csv/'+fn,encoding='utf-8',errors='replace').read(),'results')
    except Exception: continue
    for rc in cd.races:
        rs=[a for a in rc.runners if a.pos and a.ganyan]
        if len(rs)<4 or sum(a.pos==1 for a in rs)!=1: continue
        NM[(d,c,rc.no)]=[csvparse.norm(csvparse.split_name(a.name)[0].strip().upper()) for a in rs]
rows=[]
for i,r in enumerate(P):
    nm=NM.get((r['d'],r['c'],r['k']))
    if not nm or len(nm)!=len(r['g']) or r['d']<dt.date(2026,8,1): continue
    p=OOF['ırk'][i]; g=1/np.array(r['g']); g=g/g.sum(); o=list(np.argsort(-p))
    for j,n in enumerate(nm):
        K=kolon(n,r['d'])
        rows.append(dict(race=i,c=r['c'],surf=r['surf'],breed=r['breed'],tip=r['tip'],dist=r['dist'],win=j==r['y'],p=p[j],m=g[j],rk=o.index(j)+1,
                         kol=len({x['rakip'] for x in K}),kol_on=len({x['rakip'] for x in K if x['rel']=='önünde'})))
pickle.dump(rows,open('rows.pkl','wb'))
print(len(rows), len({x['race'] for x in rows}))
