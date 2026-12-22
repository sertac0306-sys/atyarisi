import glob,sys,collections,datetime as dt,numpy as np,math
sys.path.insert(0,'/home/claude/atyarisi'); from app.tjk import csvparse
exec(open('cv.py').read().split("for f in folds:")[0])
for d,r in zip(data,R): d['k']=r['k']; d['nms']=[x['nm'] for x in r['rows']]
RUN={}; O=collections.defaultdict(list); T=collections.defaultdict(list)
for fn in sorted(glob.glob('csv/*.csv')):
    ds,c=fn[4:-4].split('_'); day=dt.date.fromisoformat(ds)
    try: cd=csvparse.parse(open(fn,encoding='utf-8-sig',errors='replace').read(),'sonuc')
    except Exception as e: continue
    for i,rc in enumerate(cd.races,1):
        k=int(re.match(r'\d+',str(rc.no)).group()) if re.match(r'\d+',str(rc.no or '')) else i
        for x in rc.runners:
            o=(x.owner or '').strip(); t=(x.trainer or '').strip(); p=x.pos
            RUN[(day,c,k,x.name.strip().upper())]=(o,t)
            if p: O[o].append((day,p)); T[t].append((day,p))
def rate(L,day,win,cond,a,b):
    xs=[p for dd,p in L if 0<(day-dd).days<=win]
    return (sum(cond(p) for p in xs)+a)/(len(xs)+b), len(xs)
miss=0; NK=['tw90','tf30','ow180','of60']
for d in data:
    rows=[]
    for nm in d['nms']:
        ot=RUN.get((d['date'],d['city'],d['k'],nm))
        if not ot: miss+=1; rows.append([0.1,0.3,0.1,0.3]); continue
        o,t=ot
        rows.append([rate(T[t],d['date'],90,lambda p:p==1,1,10)[0]*10, rate(T[t],d['date'],30,lambda p:p<=3,3,10)[0]*3,
                     rate(O[o],d['date'],180,lambda p:p==1,1,10)[0]*10, rate(O[o],d['date'],60,lambda p:p<=3,3,10)[0]*3])
    d['X']=np.hstack([d['X'],np.array(rows)])
print('eşleşmeyen at',miss,'/',sum(len(d['nms']) for d in data))
K0=list(K); KK=K0+NK
def run(cols,label):
    idx=[KK.index(c) for c in cols]; ll=fav=t3=n=0; W=[]
    global K
    for f in folds:
        fs=set(f); tr=[d for d in data if d['date'] not in fs]; te=[d for d in data if d['date'] in fs]
        sub=lambda d:dict(d,X=d['X'][:,idx])
        tr2=[sub(d) for d in tr]; te2=[sub(d) for d in te]
        X=np.vstack([d['X'] for d in tr2]); mu=X.mean(0); sd=X.std(0)+1e-9
        K=cols; w=fit(tr2,mu,sd); W.append(w)
        for d in te2:
            s=((d['X']-mu)/sd)@w; p=np.exp(s-s.max()); p/=p.sum(); r=list(np.argsort(-p)).index(d['y'])
            ll+=math.log(p[d['y']]); fav+=r==0; t3+=r<3; n+=1
    print(f"{label:28s} log-olab {ll/n:.3f}  favori %{100*fav/n:.1f}  ilk3 %{100*t3/n:.1f}", dict(zip(cols,np.round(np.mean(W,0),2))) if len(cols)>len(K0) else '')
run(K0,'mevcut formül')
run(K0+['tw90','tf30'],'+ antrenör')
run(K0+['ow180','of60'],'+ sahip')
run(KK,'+ antrenör + sahip')
