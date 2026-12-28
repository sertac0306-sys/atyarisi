exec(open('/home/claude/surp/build.py').read())
rows=pickle.load(open('/home/claude/kolon/rows2.pkl','rb'))
P=[r for r in pickle.load(open('/home/claude/seg/races.pkl','rb')) if r['tip']!='diger']
NM={}
for fn in sorted(os.listdir('/home/claude/fit/csv')):
    day,c=fn[:-4].split('_'); d=dt.date.fromisoformat(day)
    if d<dt.date(2026,8,1): continue
    try: cd=csvparse.parse(open('/home/claude/fit/csv/'+fn,encoding='utf-8',errors='replace').read(),'results')
    except Exception: continue
    for rc in cd.races:
        rs=[a for a in rc.runners if a.pos and a.ganyan]
        if len(rs)<4 or sum(a.pos==1 for a in rs)!=1: continue
        NM[(d,c,rc.no)]=[(csvparse.norm(csvparse.split_name(a.name)[0].strip().upper()),a.ganyan) for a in rs]
by=collections.defaultdict(list)
for x in rows: by[x['race']].append(x)
out=[]; miss=0
for i,L in by.items():
    r0=P[i]; key=(r0['d'],r0['c'],r0['k']); nm=NM.get(key); yr=IDX.get(key)
    if not nm or not yr: miss+=1; continue
    for j,x in enumerate(L):
        n,g=nm[j]
        if not any(h['n']==n for h in yr['h']): continue
        F=feats(n,yr); F.update(x); F['ganyan']=g; F['name']=n
        out.append(F)
pickle.dump(out,open('ds.pkl','wb')); print(len(out),'at',miss,'eksik koşu')
