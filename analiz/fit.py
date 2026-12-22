import pickle, math, numpy as np, re, datetime as dt, collections, json
R=pickle.load(open('races.pkl','rb'))
R=[r for r in R if sum(x['inyil'] for x in r['rows'])>=0.9*len(r['rows'])]
PTS={1:100,2:80,3:65,4:50,5:40,6:30,7:20,8:15,9:10}
def pts(p): return PTS.get(p,5) if p else 5
def feats(race):
    rows=race['rows']; d=race['date']
    hps=[x['hp'] for x in rows if x['hp'] is not None]; lo,hi=(min(hps),max(hps)) if hps else (0,0)
    mu=np.mean(hps) if hps else 0; sd=np.std(hps) if len(hps)>1 and np.std(hps)>0 else 1
    kgs=[x['kg'] for x in rows if x['kg']]; kgm=np.mean(kgs) if kgs else 0
    F=[]
    for x in rows:
        h=x['hist'][-4:]; ws=[0.4,0.3,0.2,0.1][:len(h)]
        form=sum(pts(p)*w for (_,p,*_),w in zip(reversed(h),ws))/sum(ws) if h else 40
        hpn=(50 if hi==lo else 100*(x['hp']-lo)/(hi-lo)) if x['hp'] is not None else 30
        hpz=(x['hp']-mu)/sd if x['hp'] is not None else -1
        np_=len(x['hist']); ara=(d-x['hist'][-1][0]).days if x['hist'] else 0
        last=x['hist'][-1][1] if x['hist'] else None
        win3=sum(1 for e in x['hist'][-6:] if e[1]==1)
        top3=sum(1 for e in x['hist'][-6:] if e[1] and e[1]<=3)
        same=[e for e in x['hist'] if e[4]==x.get('surf') and abs(e[3]-x['dist'])<=200]
        s3=(sum(1 for e in same if e[1] and e[1]<=3)+0.6)/(len(same)+2)
        g=x['galop']
        F.append(dict(hpn=hpn,hpz=hpz,form=form/100,maiden=float(np_==0),lnp=math.log1p(np_),ara=min(ara,200)/100,ara60=float(ara>=60),
                      last1=float(last==1),last23=float(last in (2,3)),win6=win3,top6=top3/6,
                      g=((g if g is not None else 50)-50)/10,gmiss=float(g is None),jr=x['jrate']*10,s3=s3,kg=((x['kg'] or kgm)-kgm)/2))
    return F
K=['hpz','form','maiden','lnp','ara','ara60','last1','last23','win6','top6','g','gmiss','jr','s3','kg']
data=[]
for r in R:
    F=feats(r); X=np.array([[f[k] for k in K] for f in F]); y=np.array([x['fin']=='1' for x in r['rows']]).argmax()
    v0=np.array([1.5*(0.55*f['hpn']+0.45*f['form']*100) for f in F])
    v01=v0+v0.max()*np.array([f['g'] for f in F])*10/100*0.75*(1-np.array([f['gmiss'] for f in F]))
    cl=np.array([max(x['puan'],0.5) for x in r['rows']])
    data.append(dict(date=r['date'],city=r['city'],X=X,y=y,v0=np.maximum(v0,0.5),v01=np.maximum(v01,0.5),cl=cl,n=len(F)))
days=sorted({d['date'] for d in data}); cut=days[int(len(days)*0.7)]
tr=[d for d in data if d['date']<cut]; te=[d for d in data if d['date']>=cut]
print('koşu: eğitim',len(tr),'test',len(te),'test başlangıcı',cut)
def ll_pow(ds,key,a):
    return sum(a*math.log(d[key][d['y']])-math.log((d[key]**a).sum()) for d in ds)
def best_a(ds,key):
    return max(np.arange(0.3,4.01,0.05),key=lambda a:ll_pow(ds,key,a))
mu=np.mean(np.vstack([d['X'] for d in tr]),0); sd=np.std(np.vstack([d['X'] for d in tr]),0)+1e-9
def fitlogit(ds,l2=1.0,it=3000,lr=0.05):
    w=np.zeros(len(K))
    for i in range(it):
        g=-l2*w*1e-3*0; G=np.zeros(len(K))
        for d in ds:
            Z=(d['X']-mu)/sd; s=Z@w; p=np.exp(s-s.max()); p/=p.sum(); G+=Z[d['y']]-p@Z
        G-=l2*w
        w+=lr*G/len(ds)
    return w
w=fitlogit(tr)
def probs(d,how,a=None):
    if how=='logit':
        s=((d['X']-mu)/sd)@w; p=np.exp(s-s.max())
    else: p=d[how]**a
    return p/p.sum()
res={}
A={k:best_a(tr,k) for k in ('cl','v0','v01')}
for name,how in [('Claude puanı','cl'),('puan-v0','v0'),('puan-v0.1 (+galop)','v01'),('Yeni formül','logit')]:
    ll=fav=t3=t4=0
    for d in te:
        p=probs(d,how,A.get(how)); o=np.argsort(-p); rank=list(o).index(d['y'])
        ll+=math.log(p[d['y']]); fav+=rank==0; t3+=rank<3; t4+=rank<4
    n=len(te); res[name]=dict(ll=ll/n,fav=fav/n,t3=t3/n,t4=t4/n,a=A.get(how))
    print(f"{name:22s} a={A.get(how)}  log-olab/koşu {ll/n:.3f}  favori kazandı %{100*fav/n:.1f}  ilk3 %{100*t3/n:.1f}  ilk4 %{100*t4/n:.1f}")
# by city
print(dict(zip(K,np.round(w,3))))
json.dump(dict(K=K,mu=mu.tolist(),sd=sd.tolist(),w=w.tolist(),cut=str(cut)),open('model.json','w'))
pickle.dump((data,res),open('eval.pkl','wb'))
