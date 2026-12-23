import csv,collections,datetime as dt,numpy as np,math,sys
exec(open('cv.py').read().split("for f in folds:")[0])
for d,r in zip(data,R): d['k']=r['k']; d['nms']=[x['nm'] for x in r['rows']]
H=collections.defaultdict(list)
for row in csv.DictReader(open(sys.argv[1],encoding='utf-8')):
    H[row['at'].strip().upper()].append((dt.date.fromisoformat(row['tarih']),row))
for v in H.values(): v.sort(key=lambda x:x[0])
def gecmis(nm,day,n=3):
    return [r for d0,r in H.get(nm,[]) if d0<day][-n:]
NK=['st_on','st_ger','tek_kacak','geride_hizli','diri','st_yok']
cov=tot=0
for d in data:
    G=[gecmis(nm,d['date']) for nm in d['nms']]
    on=[(sum(r['stil']=='Önde' for r in g)+0.3)/(len(g)+1) for g in G]
    ger=[(sum(r['stil']=='Geride' for r in g)+0.3)/(len(g)+1) for g in G]
    kac=sum(1 for g,o in zip(G,on) if g and o>=0.5)
    rows=[]
    for g,o,gr in zip(G,on,ger):
        tot+=1; cov+=bool(g)
        last=g[-1] if g else None
        diri=0.0
        if last and last['son'] and last['bitis']:
            diri=float(int(last['son'])-int(last['bitis'])>=3)
        rows.append([o if g else 0.33, gr if g else 0.33, float(bool(g) and o>=0.5 and kac==1), float(bool(g) and gr>=0.5 and kac>=3), diri, float(not g)])
    d['X']=np.hstack([d['X'],np.array(rows)])
print('stil geçmişi olan at oranı %.0f%%'%(100*cov/tot)); import numpy as _n; print('15.11 sonrası koşu', sum(1 for d in data if str(d['date'])>='2026-11-15'), 'geçmişli at', _n.mean([1-x for d in data if str(d['date'])>='2026-11-15' for x in d['X'][:,-1]]))
K0=list(K); KK=K0+NK
def run(cols,label):
    idx=[KK.index(c) for c in cols]; ll=fav=t3=n=0; W=[]
    global K
    for f in folds:
        fs=set(f); tr=[dict(d,X=d['X'][:,idx]) for d in data if d['date'] not in fs]; te=[dict(d,X=d['X'][:,idx]) for d in data if d['date'] in fs]
        X=np.vstack([d['X'] for d in tr]); mu=X.mean(0); sd=X.std(0)+1e-9
        K=cols; w=fit(tr,mu,sd); W.append(w)
        for d in te:
            if str(d['date'])<'2026-11-15': continue
            s=((d['X']-mu)/sd)@w; p=np.exp(s-s.max()); p/=p.sum(); r=list(np.argsort(-p)).index(d['y'])
            ll+=math.log(p[d['y']]); fav+=r==0; t3+=r<3; n+=1
    print(f"{label:24s} log-olab {ll/n:.3f}  favori %{100*fav/n:.1f}  ilk3 %{100*t3/n:.1f}", dict(zip(cols[len(K0):],np.round(np.mean(W,0)[len(K0):],2))))
run(K0,'mevcut formül'); run(KK,'+ stil (hepsi)'); run(K0+['st_on','st_ger','st_yok'],'+ stil eğilimi'); run(K0+['tek_kacak','geride_hizli'],'+ tempo'); run(K0+['diri'],'+ diri bitirdi')
